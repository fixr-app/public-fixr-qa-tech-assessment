import { forward } from "@/lib/apiProxy";
export async function GET(req: Request, ctx: { params: Promise<{ orderId: string }> }) {
  const { orderId } = await ctx.params;
  return forward(req, `/api/orders/${orderId}/`);
}
