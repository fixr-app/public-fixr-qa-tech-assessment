import { forward } from "@/lib/apiProxy";
export async function POST(req: Request) {
  return forward(req, `/api/test/expire-holds/`);
}
