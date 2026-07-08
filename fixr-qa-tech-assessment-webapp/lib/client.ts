import type { ApiError, Order, Seat } from "@/lib/types";

export interface Result<T> { ok: boolean; status: number; data: T | ApiError; }

async function call<T>(path: string, init?: RequestInit): Promise<Result<T>> {
  const resp = await fetch(path, init);
  const data = await resp.json().catch(() => ({
    error_code: "invalid_response", detail: "Non-JSON response",
  }));
  return { ok: resp.ok, status: resp.status, data };
}

const json = (body: unknown): RequestInit => ({
  method: "POST",
  headers: { "content-type": "application/json" },
  body: JSON.stringify(body),
});

// Note: same-origin Next.js routes use NO trailing slash (Next 308-redirects
// trailing slashes). The proxy adds the slash when forwarding to Django.
export const getSeats = (eventId: string | number) =>
  call<Seat[]>(`/api/events/${eventId}/seats`);

export const createOrder = (eventId: number, seatIds: number[]) =>
  call<Order>(`/api/orders`, json({ event_id: eventId, seat_ids: seatIds }));

export const getOrder = (orderId: string | number) =>
  call<Order>(`/api/orders/${orderId}`);

export const releaseOrder = (orderId: number) =>
  call<Order>(`/api/orders/${orderId}/release`, json({}));

export const checkout = (orderId: number, paymentToken: string, idempotencyKey: string) =>
  call<Order>(`/api/orders/${orderId}/checkout`, {
    method: "POST",
    headers: { "content-type": "application/json", "Idempotency-Key": idempotencyKey },
    body: JSON.stringify({ payment_token: paymentToken }),
  });

export const resetDemo = () =>
  call<{ event_id: number; held_order_id: number }>(`/api/test/reset`, json({}));

export const expireOrder = (orderId: number) =>
  call<unknown>(`/api/test/expire-holds`, json({ order_id: orderId }));
