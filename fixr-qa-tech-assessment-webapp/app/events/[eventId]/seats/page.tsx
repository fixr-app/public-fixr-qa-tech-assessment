"use client";
import { use, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { getSeats, createOrder } from "@/lib/client";
import { SeatGrid } from "@/components/SeatGrid";
import { ErrorBanner } from "@/components/ErrorBanner";
import type { ApiError, Order, Seat } from "@/lib/types";

export default function SeatsPage({ params }: { params: Promise<{ eventId: string }> }) {
  const { eventId } = use(params);
  const router = useRouter();
  const [seats, setSeats] = useState<Seat[]>([]);
  const [selected, setSelected] = useState<Set<number>>(new Set());
  const [error, setError] = useState<ApiError | null>(null);
  const [loading, setLoading] = useState(true);

  async function load() {
    setLoading(true);
    const res = await getSeats(eventId);
    if (res.ok) { setSeats(res.data as Seat[]); setError(null); }
    else setError(res.data as ApiError);
    setLoading(false);
  }
  useEffect(() => { load(); }, [eventId]);

  function toggle(id: number) {
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else if (next.size < 6) next.add(id);
      return next;
    });
  }

  async function placeHold() {
    setError(null);
    const res = await createOrder(Number(eventId), [...selected]);
    if (res.ok) router.push(`/orders/${(res.data as Order).id}`);
    else setError(res.data as ApiError);
  }

  const count = selected.size;
  return (
    <main>
      <h1 data-testid="seats-heading">Event {eventId} — Seats</h1>
      <div className="row">
        <span data-testid="selection-count">{count} selected</span>
        <button data-testid="place-hold-btn" disabled={count < 1 || count > 6} onClick={placeHold}>
          Place hold
        </button>
        <button data-testid="refresh-seats-btn" onClick={load}>Refresh</button>
        <a data-testid="home-link" href="/">Home</a>
      </div>
      {loading ? <p data-testid="loading">Loading…</p>
               : <SeatGrid seats={seats} selectedIds={selected} onToggle={toggle} />}
      <ErrorBanner error={error} />
    </main>
  );
}
