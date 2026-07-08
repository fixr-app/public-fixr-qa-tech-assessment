const API_BASE_URL = process.env.API_BASE_URL ?? "http://127.0.0.1:8000";

export async function forward(req: Request, apiPath: string): Promise<Response> {
  const url = `${API_BASE_URL}${apiPath}`;
  const headers: Record<string, string> = {};
  const contentType = req.headers.get("content-type");
  if (contentType) headers["content-type"] = contentType;
  const idem = req.headers.get("idempotency-key");
  if (idem) headers["Idempotency-Key"] = idem;

  const hasBody = req.method !== "GET" && req.method !== "HEAD";
  const body = hasBody ? await req.text() : undefined;

  try {
    const resp = await fetch(url, { method: req.method, headers, body });
    const text = await resp.text();
    return new Response(text, {
      status: resp.status,
      headers: { "content-type": resp.headers.get("content-type") ?? "application/json" },
    });
  } catch (err) {
    return Response.json(
      { error_code: "upstream_unreachable", detail: `Cannot reach API at ${url}: ${err}` },
      { status: 502 },
    );
  }
}
