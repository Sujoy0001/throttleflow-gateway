import "server-only";

const gatewayUrl = (process.env.GATEWAY_API_URL ?? "http://127.0.0.1:8000").replace(
  /\/+$/,
  "",
);

export async function forwardToGateway(
  request: Request,
  path: string,
  options: { method?: string; body?: string } = {},
) {
  const authorization = request.headers.get("authorization");
  if (!authorization?.startsWith("Bearer ") || authorization.length <= 7) {
    return Response.json({ detail: "Admin bearer token is required." }, { status: 401 });
  }

  let upstream: Response;
  try {
    upstream = await fetch(`${gatewayUrl}${path}`, {
      method: options.method ?? "GET",
      headers: {
        authorization,
        ...(options.body ? { "content-type": "application/json" } : {}),
      },
      body: options.body,
      cache: "no-store",
    });
  } catch {
    return Response.json(
      { detail: "Could not reach the gateway API. Check GATEWAY_API_URL and server status." },
      { status: 502 },
    );
  }

  return new Response(upstream.body, {
    status: upstream.status,
    headers: {
      "content-type": upstream.headers.get("content-type") ?? "application/json",
      "cache-control": "no-store",
    },
  });
}
