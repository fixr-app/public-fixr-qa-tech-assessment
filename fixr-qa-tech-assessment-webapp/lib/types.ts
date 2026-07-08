export type SeatStatus = "available" | "held" | "sold";
export type OrderStatus = "held" | "paid" | "released" | "expired";

export interface Seat { id: number; label: string; status: SeatStatus; }
export interface Order {
  id: number; event: number; status: OrderStatus;
  hold_expires_at: string | null; created_at: string; seats: Seat[];
}
export interface ApiError { error_code: string; detail: string; }
