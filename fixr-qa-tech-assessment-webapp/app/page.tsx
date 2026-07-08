"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { resetDemo } from "@/lib/client";
import { ErrorBanner } from "@/components/ErrorBanner";
import type { ApiError } from "@/lib/types";

const DEFAULT_EVENT = process.env.NEXT_PUBLIC_DEFAULT_EVENT_ID ?? "1";

export default function Home() {
  const router = useRouter();
  const [eventId, setEventId] = useState(DEFAULT_EVENT);
  const [orderId, setOrderId] = useState("");
  const [error, setError] = useState<ApiError | null>(null);

  async function onReset() {
    setError(null);
    const res = await resetDemo();
    if (res.ok) router.push(`/events/${(res.data as { event_id: number }).event_id}/seats`);
    else setError(res.data as ApiError);
  }

  return (
    <main>
      <h1 data-testid="home-heading">Ticketing Web App</h1>

      <div className="row">
        <label>Event ID:&nbsp;
          <input data-testid="event-id-input" value={eventId}
                 onChange={(e) => setEventId(e.target.value)} />
        </label>
        <button data-testid="view-seats-btn"
                onClick={() => router.push(`/events/${eventId}/seats`)}>
          View seats
        </button>
      </div>

      <div className="row">
        <label>Order ID:&nbsp;
          <input data-testid="order-id-input" value={orderId}
                 onChange={(e) => setOrderId(e.target.value)} />
        </label>
        <button data-testid="view-order-btn" disabled={!orderId}
                onClick={() => router.push(`/orders/${orderId}`)}>
          View order
        </button>
      </div>

      <div className="row">
        <button data-testid="reset-demo-btn" onClick={onReset}>Reset demo data</button>
      </div>

      <ErrorBanner error={error} />
    </main>
  );
}
