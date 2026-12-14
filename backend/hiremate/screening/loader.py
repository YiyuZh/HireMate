"""Resume file extraction (TXT / DOCX / PDF / Image) with OCR fallback."""

from __future__ import annotations

import io
import re
import shutil
from dataclasses import dataclass
from typing import Any

FALLBACK_TEXT = "[未提取到稳定文本，请人工核对后再评估]"
OCR_LANG = "chi_sim+eng"
PDF_OCR_DPI = 300
OCR_UPSCALE_TRIGGER = 2000
OCR_UPSCALE_TARGET = 2800
OCR_DOWNSCALE_TRIGGER = 4200
OCR_DOWNSCALE_TARGET = 3600
TESSERACT_PSM_CONFIGS = ("--oem 3 --psm 6", "--oem 3 --psm 11", "--oem 3 --psm 3", "")

SUPPORTED_EXTENSIONS = (".txt", ".docx", ".pdf", ".png", ".jpg", ".jpeg")

_SPACE_RE = re.compile(r"[ \t\f\v]+")
_MULTI_BLANK_RE = re.compile(r"\n{3,}")
_NOISE_REPEAT_RE = re.compile(r"([^\w\s\u4e00-\u9fff])\1{4,}")
_DATE_RE = re.compile(r"(20\d{2}\s*[./-]\s*\d{1,2})|(20\d{2}\s*年\s*\d{1,2}\s*月)")
_RESUME_KEYWORDS = (
    "教育背景", "教育经历", "工作经历", "实习经历", "项目经历", "项目经验", "技能", "专业技能",
    "技术栈", "校园经历", "自我评价", "个人简介", "本科", "硕士", "博士",
    "education", "experience", "internship", "project", "skills", "university",
)


@dataclass
class LoadedResume:
    text: str
    method: str  # text | ocr | failed
    quality: str  # ok | weak
    parse_status: str  # ok | weak | failed
    can_evaluate: bool
    used_ocr: bool
    file_type: str
    message: str
    quality_metrics: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "text": self.text,
            "method": self.method,
            "quality": self.quality,
            "parse_status": self.parse_status,
            "can_evaluate": self.can_evaluate,
            "used_ocr": self.used_ocr,
            "file_type": self.file_type,
            "message": self.message,
            "quality_metrics": dict(self.quality_metrics),
        }


def clean_extracted_text(text: str) -> str:
    raw = (text or "").replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "")
    lines = [_SPACE_RE.sub(" ", line).strip() for line in raw.split("\n")]
    cleaned = "\n".join(lines)
    cleaned = _NOISE_REPEAT_RE.sub(r"\1\1", cleaned)
    cleaned = _MULTI_BLANK_RE.sub("\n\n", cleaned)
    return cleaned.strip()


def repair_ocr_text(text: str) -> str:
    cleaned = clean_extracted_text(text)
    cleaned = re.sub(r"(?<=[\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])", "", cleaned)
    cleaned = re.sub(r"((?:19|20)\d{2})\s*[./]\s*(\d{1,2})", r"\1.\2", cleaned)
    cleaned = re.sub(r"((?:19|20)\d{2})\s*年\s*(\d{1,2})\s*月?", r"\1年\2月", cleaned)
    return clean_extracted_text(cleaned)


def analyze_text_quality(text: str) -> dict[str, Any]:
    clean = clean_extracted_text(text)
    if not clean or clean == FALLBACK_TEXT:
        return {
            "clean_text": "",
            "length": 0,
            "readable_lines": 0,
            "keyword_hits": 0,
            "has_time_pattern": False,
            "meaningful_ratio": 0.0,
            "score": 0,
            "weak": True,
        }

    non_ws = re.sub(r"\s+", "", clean)
    meaningful = re.findall(r"[\u4e00-\u9fffA-Za-z0-9]", non_ws)
    meaningful_ratio = len(meaningful) / max(1, len(non_ws))
    readable_lines = sum(1 for line in clean.split("\n") if len(re.findall(r"[\u4e00-\u9fffA-Za-z0-9]", line)) >= 4)
    lower = clean.lower()
    keyword_hits = sum(1 for kw in _RESUME_KEYWORDS if kw in lower)
    has_time = bool(_DATE_RE.search(clean))

    score = 0
    score += min(40, len(meaningful) // 8)
    score += min(30, keyword_hits * 8)
    score += 15 if has_time else 0
    score += 15 if readable_lines >= 4 else readable_lines * 3
    if meaningful_ratio < 0.45:
        score = max(0, score - 25)

    weak = len(meaningful) < 60 or meaningful_ratio < 0.45 or (keyword_hits == 0 and readable_lines < 4)
    return {
        "clean_text": clean,
        "length": len(clean),
        "readable_lines": readable_lines,
        "keyword_hits": keyword_hits,
        "has_time_pattern": has_time,
        "meaningful_ratio": round(meaningful_ratio, 3),
        "score": score,
        "weak": weak,
    }


def _tesseract_available() -> bool:
    return shutil.which("tesseract") is not None


def _poppler_available() -> bool:
    return shutil.which("pdftoppm") is not None or shutil.which("pdfinfo") is not None


def _decode_txt(raw: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "gb18030", "gbk", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def _extract_docx(raw: bytes) -> str:
    from docx import Document

    doc = Document(io.BytesIO(raw))
    parts: list[str] = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text and cell.text.strip()]
            if cells:
                parts.append(" | ".join(dict.fromkeys(cells)))
    return clean_extracted_text("\n".join(parts))


def _extract_pdf_text(raw: bytes) -> str:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(raw))
    pages: list[str] = []
    total = len(reader.pages)
    for idx, page in enumerate(reader.pages, start=1):
        extracted = clean_extracted_text(page.extract_text() or "")
        if extracted:
            pages.append(f"[第{idx}页]\n{extracted}" if total > 1 else extracted)
    return clean_extracted_text("\n\n".join(pages))


def _otsu_threshold(grayscale_image: Any) -> int:
    histogram = grayscale_image.histogram()[:256]
    total = sum(histogram)
    if total <= 0:
        return 180
    sum_total = sum(i * count for i, count in enumerate(histogram))
    sum_bg = 0.0
    weight_bg = 0.0
    max_var = -1.0
    threshold = 180
    for i, count in enumerate(histogram):
        weight_bg += count
        if weight_bg <= 0:
            continue
        weight_fg = total - weight_bg
        if weight_fg <= 0:
            break
        sum_bg += i * count
        mean_bg = sum_bg / weight_bg
        mean_fg = (sum_total - sum_bg) / weight_fg
        var = weight_bg * weight_fg * (mean_bg - mean_fg) ** 2
        if var > max_var:
            max_var = var
            threshold = i
    return max(96, min(208, int(threshold)))


def _preprocess_variants(image: Any) -> list[tuple[str, Any]]:
    from PIL import Image, ImageEnhance, ImageFilter, ImageOps

    working = ImageOps.exif_transpose(image)
    working.load()
    if working.mode not in {"RGB", "L"}:
        working = working.convert("RGB")

    max_side = max(working.size)
    target = OCR_UPSCALE_TARGET if max_side < OCR_UPSCALE_TRIGGER else (OCR_DOWNSCALE_TARGET if max_side > OCR_DOWNSCALE_TRIGGER else None)
    if target and max_side > 0:
        scale = target / max_side
        new_size = (max(1, int(round(working.size[0] * scale))), max(1, int(round(working.size[1] * scale))))
        resampling = getattr(Image, "Resampling", Image)
        working = working.resize(new_size, resampling.LANCZOS)

    gray = ImageOps.grayscale(working)
    contrasted = ImageEnhance.Contrast(ImageOps.autocontrast(gray, cutoff=1)).enhance(1.35)
    sharpened = contrasted.filter(ImageFilter.UnsharpMask(radius=1.2, percent=180, threshold=3))
    threshold = _otsu_threshold(sharpened)
    binary = sharpened.point(lambda px, t=threshold: 255 if px > t else 0, mode="1").convert("L")
    return [("enhanced", sharpened), ("binary", binary)]


def _ocr_pil_image(image: Any) -> str:
    import pytesseract

    if not _tesseract_available():
        raise ValueError("未检测到 tesseract，无法执行 OCR 识别。")

    best_text = ""
    best_rank = (-1, -1)
    for idx, (_, variant) in enumerate(_preprocess_variants(image)):
        if idx > 0 and best_text and not analyze_text_quality(best_text)["weak"]:
            break
        for cfg in TESSERACT_PSM_CONFIGS:
            raw = (pytesseract.image_to_string(variant, lang=OCR_LANG, config=cfg) if cfg else pytesseract.image_to_string(variant, lang=OCR_LANG)) or ""
            repaired = repair_ocr_text(raw)
            analysis = analyze_text_quality(repaired)
            rank = (int(analysis["score"]), int(analysis["length"]))
            if rank > best_rank:
                best_rank = rank
                best_text = analysis["clean_text"]
            if not analysis["weak"]:
                break
    return best_text


def _ocr_pdf_bytes(raw: bytes) -> str:
    from PIL import Image

    images: list[Any] = []
    try:
        import pymupdf

        doc = pymupdf.open(stream=raw, filetype="pdf")
        try:
            for page in doc:
                pix = page.get_pixmap(dpi=PDF_OCR_DPI, alpha=False)
                images.append(Image.frombytes("RGB", [pix.width, pix.height], pix.samples))
        finally:
            doc.close()
    except Exception:
        if _poppler_available():
            from pdf2image import convert_from_bytes

            images = convert_from_bytes(raw, dpi=PDF_OCR_DPI)
        else:
            raise

    page_texts: list[str] = []
    total = len(images)
    for idx, img in enumerate(images, start=1):
        text = _ocr_pil_image(img)
        if text:
            page_texts.append(f"[第{idx}页]\n{text}" if total > 1 else text)
    return clean_extracted_text("\n\n".join(page_texts))


def _build_result(
    text: str,
    *,
    method: str,
    file_type: str,
    used_ocr: bool,
    success_msg: str,
    weak_msg: str,
    empty_msg: str = "未能从文件中提取有效文本，请人工核对或更换清晰文件。",
) -> LoadedResume:
    analysis = analyze_text_quality(text)
    clean = analysis["clean_text"]
    if not clean:
        return LoadedResume(
            text=FALLBACK_TEXT,
            method="failed" if method != "ocr" else "ocr",
            quality="weak",
            parse_status="failed",
            can_evaluate=False,
            used_ocr=used_ocr,
            file_type=file_type,
            message=empty_msg,
            quality_metrics={k: v for k, v in analysis.items() if k != "clean_text"},
        )
    quality = "weak" if analysis["weak"] else "ok"
    return LoadedResume(
        text=clean,
        method=method,
        quality=quality,
        parse_status=quality,
        can_evaluate=True,
        used_ocr=used_ocr,
        file_type=file_type,
        message=weak_msg if quality == "weak" else success_msg,
        quality_metrics={k: v for k, v in analysis.items() if k != "clean_text"},
    )


def load_resume_bytes(filename: str, raw: bytes) -> LoadedResume:
    """Extract resume text from uploaded file bytes."""
    lower = (filename or "").lower().strip()
    if lower.endswith(".txt"):
        return _build_result(
            _decode_txt(raw),
            method="text",
            file_type="txt",
            used_ocr=False,
            success_msg="TXT 文本提取成功。",
            weak_msg="TXT 提取完成，但有效内容偏少，建议人工复核。",
        )

    if lower.endswith(".docx"):
        return _build_result(
            _extract_docx(raw),
            method="text",
            file_type="docx",
            used_ocr=False,
            success_msg="DOCX 文本提取成功。",
            weak_msg="DOCX 提取完成，但有效内容偏少，建议人工复核。",
        )

    if lower.endswith(".pdf"):
        pdf_text = ""
        try:
            pdf_text = _extract_pdf_text(raw)
        except Exception:
            pdf_text = ""

        primary = analyze_text_quality(pdf_text)
        if primary["clean_text"] and not primary["weak"]:
            return _build_result(
                pdf_text,
                method="text",
                file_type="pdf",
                used_ocr=False,
                success_msg="PDF 文本提取成功。",
                weak_msg="PDF 提取完成，但文本质量较弱，建议人工复核。",
            )

        # Weak or empty PDF text -> try OCR fallback if runtime available.
        try:
            ocr_text = _ocr_pdf_bytes(raw)
            ocr_analysis = analyze_text_quality(ocr_text)
            if (ocr_analysis["score"], ocr_analysis["length"]) > (primary["score"], primary["length"]):
                return _build_result(
                    ocr_text,
                    method="ocr",
                    file_type="pdf",
                    used_ocr=True,
                    success_msg="扫描件 PDF 已通过 OCR 识别提取成功。",
                    weak_msg="扫描件 PDF 已尝试 OCR，但清晰度仍偏弱，建议人工复核。",
                )
        except Exception as exc:
            if not primary["clean_text"]:
                return _build_result(
                    "",
                    method="failed",
                    file_type="pdf",
                    used_ocr=False,
                    success_msg="",
                    weak_msg="",
                    empty_msg=f"PDF 文本为空且 OCR 回退不可用：{exc}",
                )

        return _build_result(
            pdf_text,
            method="text",
            file_type="pdf",
            used_ocr=False,
            success_msg="PDF 文本提取成功。",
            weak_msg="PDF 文本质量较弱（已尝试 OCR 对比），建议人工复核。",
        )

    if lower.endswith((".png", ".jpg", ".jpeg")):
        from PIL import Image

        try:
            img = Image.open(io.BytesIO(raw))
            ocr_text = _ocr_pil_image(img)
        except Exception as exc:
            return _build_result(
                "",
                method="failed",
                file_type=lower.rsplit(".", 1)[-1],
                used_ocr=True,
                success_msg="",
                weak_msg="",
                empty_msg=f"图片 OCR 识别失败：{exc}",
            )
        return _build_result(
            ocr_text,
            method="ocr",
            file_type=lower.rsplit(".", 1)[-1],
            used_ocr=True,
            success_msg="图片简历 OCR 识别成功。",
            weak_msg="图片简历 OCR 已完成，但有效内容偏少，建议人工复核。",
        )

    raise ValueError("不支持的文件格式，请上传 txt / pdf / docx / png / jpg / jpeg。")


def check_ocr_capabilities() -> dict[str, Any]:
    deps: dict[str, bool] = {}
    for name, module in (("pillow", "PIL"), ("pytesseract", "pytesseract"), ("pymupdf", "pymupdf"), ("pdf2image", "pdf2image")):
        try:
            __import__(module)
            deps[name] = True
        except ModuleNotFoundError:
            deps[name] = False

    tesseract_ok = _tesseract_available()
    poppler_ok = _poppler_available()
    image_ocr_available = deps["pillow"] and deps["pytesseract"] and tesseract_ok
    pdf_ocr_available = tesseract_ok and deps["pytesseract"] and (
        (deps["pymupdf"] and deps["pillow"]) or (deps["pdf2image"] and poppler_ok)
    )
    hints: list[str] = []
    if not tesseract_ok:
        hints.append("未检测到 tesseract 可执行程序，图片和扫描版 PDF 的 OCR 回退暂不可用。")
    if image_ocr_available and pdf_ocr_available:
        hints.append("OCR 运行环境就绪：支持图片简历与扫描版 PDF 的自动 OCR 识别。")
    elif image_ocr_available:
        hints.append("图片 OCR 就绪；扫描版 PDF 需安装 PyMuPDF 或 poppler。")

    return {
        "image_ocr_available": image_ocr_available,
        "pdf_ocr_available": pdf_ocr_available,
        "dependencies": deps,
        "runtime": {"tesseract": tesseract_ok, "poppler": poppler_ok},
        "hints": hints,
    }
