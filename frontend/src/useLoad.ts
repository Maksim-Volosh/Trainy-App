import { useCallback, useEffect, useState } from 'react';

export interface Loaded<T> {
  data: T | undefined;
  error: unknown;
  reload: () => void;
  /** Shows a newer answer at once, without the page going blank for a reload. */
  replace: (data: T) => void;
}

/** Runs `load` again when it changes; answers of replaced requests are ignored. */
export function useLoad<T>(load: () => Promise<T>): Loaded<T> {
  const [state, setState] = useState<{ data?: T; error?: unknown }>({});
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let active = true;
    load().then(
      (data) => active && setState({ data }),
      (error: unknown) => active && setState({ error }),
    );
    return () => {
      active = false;
    };
  }, [load, attempt]);

  const reload = useCallback(() => {
    setState({});
    setAttempt((value) => value + 1);
  }, []);

  const replace = useCallback((data: T) => setState({ data }), []);

  return { data: state.data, error: state.error, reload, replace };
}
