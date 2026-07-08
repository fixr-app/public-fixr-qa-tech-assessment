export function getOrCreateIdempotencyKey(orderId: number): string {
  const storageKey = `idem:${orderId}`;
  let key = localStorage.getItem(storageKey);
  if (!key) {
    key = crypto.randomUUID();
    localStorage.setItem(storageKey, key);
  }
  return key;
}
