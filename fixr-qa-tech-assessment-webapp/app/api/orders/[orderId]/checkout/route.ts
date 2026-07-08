import { forward } from "@/lib/apiProxy";
export async function POST(req: Request, ctx: { params: Promise<{ orderId: string }> }) {
  const { orderId } = await ctx.params;
  return forward(req, `/api/orders/${orderId}/checkout/`);
}
