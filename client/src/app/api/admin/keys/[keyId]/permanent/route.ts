import { forwardToGateway } from "@/lib/server/gateway";

export function DELETE(
  request: Request,
  { params }: { params: Promise<{ keyId: string }> },
) {
  return params.then(({ keyId }) =>
    forwardToGateway(request, `/admin/keys/${encodeURIComponent(keyId)}/permanent`, {
      method: "DELETE",
    }),
  );
}
