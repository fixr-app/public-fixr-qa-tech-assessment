import type { ApiError } from "@/lib/types";

export function ErrorBanner({ error }: { error: ApiError | null }) {
  if (!error) return null;
  return (
    <div className="error-banner" data-testid="error-banner">
      <strong data-testid="error-code">{error.error_code}</strong>
      <div data-testid="error-detail">{error.detail}</div>
    </div>
  );
}
