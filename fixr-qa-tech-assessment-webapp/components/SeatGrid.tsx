import type { Seat } from "@/lib/types";

export function SeatGrid({
  seats, selectedIds, onToggle,
}: { seats: Seat[]; selectedIds: Set<number>; onToggle: (id: number) => void; }) {
  return (
    <div className="seat-grid" data-testid="seat-grid">
      {seats.map((s) => {
        const selected = selectedIds.has(s.id);
        const disabled = s.status !== "available";
        return (
          <button
            key={s.id}
            className={`seat ${s.status}${selected ? " selected" : ""}`}
            data-testid={`seat-${s.label}`}
            data-status={s.status}
            disabled={disabled}
            onClick={() => onToggle(s.id)}
          >
            {s.label}
          </button>
        );
      })}
    </div>
  );
}
