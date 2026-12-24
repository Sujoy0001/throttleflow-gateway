import { forwardToGateway } from "@/lib/server/gateway";

export function GET(request: Request) {
  return forwardToGateway(request, "/admin/keys");
}

export async function POST(request: Request) {
  const body = await request.text();
  return forwardToGateway(request, "/admin/keys", { method: "POST", body });
}
