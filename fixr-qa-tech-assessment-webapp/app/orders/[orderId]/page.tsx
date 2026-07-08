"use client";
import { use, useEffect, useState } from "react";
import { getOrder, checkout, releaseOrder, expireOrder } from "@/lib/client";
import { getOrCreateIdempotencyKey } from "@/lib/idempotency";
import { Countdown } from "@/components/Countdown";
import { PaymentTokenPicker } from "@/components/PaymentTokenPicker";
import { ErrorBanner } from "@/components/ErrorBanner";
import type { ApiError, Order } from "@/lib/types";

export default function OrderPage({ params }: { params: Promise<{ orderId: string }> }) {
  const { orderId } = use(params);
  const id = Number(orderId);
  const [order, setOrder] = useState<Order | null>(null);
  const [token, setToken] = useState("tok_success");
  const [idemKey, setIdemKey] = useState("");
  const [error, setError] = useState<ApiError | null>(null);

  async function load() {
    const res = await getOrder(id);
    if (res.ok) { setOrder(res.data as Order); setError(null); }
    else setError(res.data as ApiError);
  }
  useEffect(() => { load(); setIdemKey(getOrCreateIdempotencyKey(id)); }, [id]);

  async function doCheckout() {
    setError(null);
    const res = await checkout(id, token, idemKey);
    if (res.ok) setOrder(res.data as Order);
    else setError(res.data as ApiError);
  }
  async function doRelease() {
    setError(null);
    const res = await releaseOrder(id);
    if (res.ok) setOrder(res.data as Order); else setError(res.data as ApiError);
  }
  async function doExpire() {
    setError(null);
    await expireOrder(id);
    await load();
  }

  if (!order && !error) return <p data-testid="loading">Loading…</p>;

  return (
    <main>
      <h1 data-testid="order-heading">Order {orderId}</h1>
      {order && (
        <>
          <div className="row">
            Status: <span className="status-pill" data-testid="order-status">{order.status}</span>
          </div>
          <div className="row">Hold expires in: <Countdown expiresAt={order.hold_expires_at} /></div>
          <div className="row">
            Idempotency key: <code data-testid="idempotency-key">{idemKey}</code>
          </div>
          <ul data-testid="order-seats">
            {order.seats.map((s) => (
              <li key={s.id} data-testid={`order-seat-${s.label}`} data-status={s.status}>
                {s.label}: {s.status}
              </li>
            ))}
          </ul>
          <PaymentTokenPicker value={token} onChange={setToken} />
          <div className="row">
            <button data-testid="checkout-btn" onClick={doCheckout}>Checkout</button>
            <button data-testid="release-btn" onClick={doRelease}>Release</button>
            <button data-testid="expire-btn" onClick={doExpire}>Force expire (test)</button>
            <button data-testid="refresh-order-btn" onClick={load}>Refresh</button>
            <a data-testid="home-link" href="/">Home</a>
          </div>
        </>
      )}
      <ErrorBanner error={error} />
    </main>
  );
}
