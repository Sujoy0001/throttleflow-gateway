import { forwardToGateway } from "@/lib/server/gateway";

export function GET(request: Request) {
  const { searchParams } = new URL(request.url);
  const minutes = searchParams.get("minutes") ?? "60";
  return forwardToGateway(
    request,
    `/admin/analytics/timeseries?minutes=${encodeURIComponent(minutes)}`,
  );
}
