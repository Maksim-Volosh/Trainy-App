import { useEffect } from 'react';

/** Keeps the screen on; where the browser cannot do it, nothing happens. */
export function useWakeLock(enabled: boolean): void {
  useEffect(() => {
    const wakeLock = 'wakeLock' in navigator ? navigator.wakeLock : undefined;
    if (!enabled || !wakeLock) return;
    let lock: Promise<WakeLockSentinel | null> = Promise.resolve(null);
    const release = () => void lock.then((held) => held?.release()).catch(() => undefined);
    const take = () => {
      if (document.visibilityState !== 'visible') return;
      release();
      lock = wakeLock.request('screen').catch(() => null);
    };
    take();
    // The system drops the lock when the app is hidden.
    document.addEventListener('visibilitychange', take);
    return () => {
      document.removeEventListener('visibilitychange', take);
      release();
    };
  }, [enabled]);
}
