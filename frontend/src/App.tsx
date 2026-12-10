import { useCallback, useEffect, useState } from 'react';

import { ApiError, getMe, getProfile, saveProfile, type Profile, type User } from './api/client';
import { Home } from './Home';
import { t } from './i18n';
import { Tour } from './screens/guide';
import { Onboarding } from './screens/Onboarding';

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

/** The first run: the questionnaire, then the tour; neither blocks the app. */
function Start({ user }: { user: User }) {
  const [profile, setProfile] = useState<Profile | null>();
  const [newProgram, setNewProgram] = useState(false);

  useEffect(() => {
    getProfile().then(
      (data) => setProfile(data.onboarded === false || data.tour_seen === false ? data : null),
      () => setProfile(null),
    );
  }, []);

  if (profile === undefined) return null;
  if (profile === null) return <Home user={user} newProgram={newProgram} />;
  if (profile.onboarded === false) {
    return (
      <Onboarding
        profile={profile}
        onDone={(create) => {
          setNewProgram(create);
          // Nobody new has seen the tour yet.
          setProfile({ ...profile, onboarded: true, tour_seen: false });
        }}
      />
    );
  }
  const seen = () => {
    setProfile(null);
    // Read again: the questionnaire may have changed the answers a moment ago.
    getProfile()
      .then((data) => saveProfile({ ...data, tour_seen: true }))
      .catch(() => undefined);
  };
  return <Tour onDone={seen} />;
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
      return <Start user={state.user} />;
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
