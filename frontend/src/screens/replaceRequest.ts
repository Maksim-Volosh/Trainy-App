import type { ReplaceReason } from '../api/client';

/** What the home screen already knows: which exercise is replaced and why. */
interface ReplaceRequest {
  exerciseId: number;
  reason: ReplaceReason;
}

/** "Replace today" on the home screen: the workout opens on this exercise's choices. */
let wanted: ReplaceRequest | null = null;

export const askToReplace = (exerciseId: number, reason: ReplaceReason) => {
  wanted = { exerciseId, reason };
};

/** The workout was not started after all: the next one must not open on a replacement. */
export const forgetReplace = () => {
  wanted = null;
};

export function takeReplaceRequest(): ReplaceRequest | null {
  const found = wanted;
  wanted = null;
  return found;
}
