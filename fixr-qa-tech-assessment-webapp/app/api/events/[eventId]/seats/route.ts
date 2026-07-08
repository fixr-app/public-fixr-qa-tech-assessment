import { forward } from "@/lib/apiProxy";
export async function GET(req: Request, ctx: { params: Promise<{ eventId: string }> }) {
  const { eventId } = await ctx.params;
  return forward(req, `/api/events/${eventId}/seats/`);
}
