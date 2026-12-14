const API_BASE = "/api";

function getCookie(name) {
  if (typeof document === "undefined") return "";
  const prefix = `${encodeURIComponent(name)}=`;
  const parts = document.cookie.split(";");
  for (const part of parts) {
    const trimmed = part.trim();
    if (trimmed.startsWith(prefix)) {
      return decodeURIComponent(trimmed.slice(prefix.length));
    }
  }
  return "";
}

export class ApiError extends Error {
  constructor(message, status, payload = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.payload = payload;
  }
}

async function request(path, options = {}) {
  const { method = "GET", body, isFormData = false, headers = {} } = options;
  const reqHeaders = { ...headers };
  if (!["GET", "HEAD", "OPTIONS"].includes(method.toUpperCase())) {
    const csrf = getCookie("hm_csrf");
    if (csrf) {
      reqHeaders["X-CSRF-Token"] = csrf;
    }
  }

  let payload = body;
  if (body !== undefined && !isFormData) {
    reqHeaders["Content-Type"] = "application/json";
    payload = JSON.stringify(body);
  }

  const response = await fetch(`${API_BASE}${path}`, {
    method,
    headers: reqHeaders,
    body: payload,
    credentials: "include",
  });

  const contentType = response.headers.get("content-type") || "";
  let data = null;
  if (contentType.includes("application/json")) {
    data = await response.json();
  } else {
    data = await response.text();
  }

  if (!response.ok) {
    const detail =
      (data && typeof data === "object" && (data.detail || data.message)) ||
      (typeof data === "string" && data.slice(0, 160)) ||
      `请求失败（HTTP ${response.status}）`;
    throw new ApiError(String(detail), response.status, data);
  }

  return data;
}

export const api = {
  // System
  health: () => request("/health"),
  profiles: () => request("/profiles"),

  // Auth
  me: () => request("/auth/me"),
  login: (payload) => request("/auth/login", { method: "POST", body: payload }),
  register: (payload) => request("/auth/register", { method: "POST", body: payload }),
  demoLogin: () => request("/auth/demo", { method: "POST" }),
  logout: () => request("/auth/logout", { method: "POST" }),

  // Jobs
  listJobs: () => request("/jobs"),
  getJob: (jobId) => request(`/jobs/${jobId}`),
  createJob: (payload) => request("/jobs", { method: "POST", body: payload }),
  updateJob: (jobId, payload) => request(`/jobs/${jobId}`, { method: "PUT", body: payload }),
  deleteJob: (jobId) => request(`/jobs/${jobId}`, { method: "DELETE" }),
  exportJobCsvUrl: (jobId) => `${API_BASE}/jobs/${jobId}/export.csv`,

  // Screening
  screenText: (jobId, payload) =>
    request(`/jobs/${jobId}/screen/text`, { method: "POST", body: payload }),
  screenFiles: (jobId, formData) =>
    request(`/jobs/${jobId}/screen/files`, { method: "POST", body: formData, isFormData: true }),

  // Candidates
  listCandidates: (params = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== null && String(value).trim() !== "") {
        qs.set(key, String(value));
      }
    });
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return request(`/candidates${suffix}`);
  },
  getCandidate: (candidateId) => request(`/candidates/${candidateId}`),
  triggerAiReview: (candidateId, payload = { enabled: true }) =>
    request(`/candidates/${candidateId}/ai-review`, { method: "POST", body: payload }),
  rescoreCandidate: (candidateId) =>
    request(`/candidates/${candidateId}/rescore`, { method: "POST" }),
  updateHumanDecision: (candidateId, payload) =>
    request(`/candidates/${candidateId}/human-decision`, { method: "PUT", body: payload }),
  deleteCandidate: (candidateId) =>
    request(`/candidates/${candidateId}`, { method: "DELETE" }),

  // AI settings
  getAiSettings: () => request("/ai/settings"),
  updateAiSettings: (payload) => request("/ai/settings", { method: "PUT", body: payload }),
  testAiConnection: (payload) => request("/ai/test-connection", { method: "POST", body: payload }),
};
