import { useQuery } from "@tanstack/react-query";
import { Navigate, useLocation } from "react-router-dom";
import { api } from "../lib/api";

export default function RequireAuth({ children }) {
  const location = useLocation();
  const { data, isLoading, isError } = useQuery({
    queryKey: ["auth", "me"],
    queryFn: api.me,
    retry: false,
    staleTime: 60_000,
  });

  if (isLoading) {
    return (
      <div className="min-h-screen bg-canvas p-6">
        <div className="mx-auto max-w-5xl space-y-4">
          <div className="h-10 w-48 animate-pulse rounded-md bg-line" />
          <div className="grid grid-cols-1 gap-4 lg:grid-cols-[340px_1fr]">
            <div className="h-[420px] animate-pulse rounded-lg bg-paper border border-line" />
            <div className="h-[420px] animate-pulse rounded-lg bg-paper border border-line" />
          </div>
        </div>
      </div>
    );
  }

  if (isError || !data?.user) {
    return <Navigate to="/login" state={{ from: location.pathname }} replace />;
  }

  return children;
}
