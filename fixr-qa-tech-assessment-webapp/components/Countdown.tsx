"use client";
import { useEffect, useState } from "react";

export function Countdown({ expiresAt }: { expiresAt: string | null }) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const t = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(t);
  }, []);
  if (!expiresAt) return <span data-testid="countdown">—</span>;
  const remainingMs = new Date(expiresAt).getTime() - now;
  if (remainingMs <= 0) return <span data-testid="countdown" data-expired="true">expired</span>;
  const secs = Math.ceil(remainingMs / 1000);
  return <span data-testid="countdown" data-expired="false">{secs}s</span>;
}
