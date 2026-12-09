import { useCallback, useEffect, useState } from 'react';

import { ApiError, getMe, type User } from './api/client';
import { t } from './i18n';

type State =
  | { kind: 'loading' }
  | { kind: 'ready'; user: User }
  | { kind: 'soon' }
  | { kind: 'outside' }
  | { kind: 'error' };

function toState(error: unknown): State {
  if (error instanceof ApiError && error.status === 403) return { kind: 'soon' };
  if (error instanceof ApiError && error.status === 401) return { kind: 'outside' };
  return { kind: 'error' };
}

export function App() {
  const [state, setState] = useState<State>({ kind: 'loading' });

  const load = useCallback(() => {
    getMe()
      .then((user) => setState({ kind: 'ready', user }))
      .catch((error: unknown) => setState(toState(error)));
  }, []);

  useEffect(load, [load]);

  const retry = () => {
    setState({ kind: 'loading' });
    load();
  };

  switch (state.kind) {
    case 'loading':
      return (
        <main className="screen" aria-busy="true" aria-label={t('loading')}>
          <div className="skeleton skeleton-title" />
          <div className="skeleton" />
        </main>
      );
    case 'ready':
      return (
        <main className="screen">
          <h1>{t('home.greeting', { name: state.user.first_name })}</h1>
          <p>{t('home.subtitle')}</p>
        </main>
      );
    case 'soon':
      return (
        <main className="screen">
          <h1>{t('soon.title')}</h1>
        </main>
      );
    case 'outside':
      return (
        <main className="screen">
          <h1>{t('outside.title')}</h1>
          <p>{t('outside.text')}</p>
        </main>
      );
    case 'error':
      return (
        <main className="screen">
          <h1>{t('error.title')}</h1>
          <p>{t('error.text')}</p>
          <button type="button" onClick={retry}>
            {t('error.retry')}
          </button>
        </main>
      );
  }
}
