/** Seconds left of a rest, by the server's clock; negative once it is over. */
export function restLeft(endsAt: string, clockOffsetMs: number, now: number): number {
  return Math.ceil((Date.parse(endsAt) - (now + clockOffsetMs)) / 1000);
}

/** How far the phone's clock is behind the server's. */
export function clockOffset(serverTime: string, receivedAt: number): number {
  return Date.parse(serverTime) - receivedAt;
}
