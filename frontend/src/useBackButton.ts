import { useEffect, useRef } from 'react';

/** Telegram's back button leads one stage back while a handler is given; without one it is hidden. */
export function useBackButton(handler: (() => void) | null) {
  const latest = useRef(handler);
  useEffect(() => {
    latest.current = handler;
  });
  const present = handler !== null;
  useEffect(() => {
    const button = window.Telegram?.WebApp.BackButton;
    if (!button || !present) return;
    const press = () => latest.current?.();
    button.onClick(press);
    button.show();
    return () => {
      button.offClick(press);
      button.hide();
    };
  }, [present]);
}
