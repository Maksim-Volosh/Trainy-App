/** Short messages that something was saved or removed; shown by <Toasts /> wherever the user is. */

export type Notice =
  | 'saved'
  | 'deleted'
  | 'setDeleted'
  | 'setRemoved'
  | 'exerciseRemoved'
  | 'exerciseAdded'
  | 'exerciseReplaced'
  | 'exerciseRestored'
  | 'exerciseStopped'
  | 'programActivated';

type Listener = (notice: Notice) => void;

const listeners = new Set<Listener>();

export function notify(notice: Notice): void {
  listeners.forEach((listener) => listener(notice));
}

export function subscribe(listener: Listener): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}
