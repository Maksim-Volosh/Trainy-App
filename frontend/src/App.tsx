import { useCallback, useEffect, useState } from 'react';

import { Coach } from './Coach';
import { applyAccent, applyBlueCups } from './accent';
import {
  ApiError,
  getCoachSettings,
  getMe,
  getProfile,
  saveProfile,
  type Profile,
  type User,
} from './api/client';
import { Home } from './Home';
import { hasChosenLanguage, t } from './i18n';
import { LanguageChoice } from './screens/LanguageChoice';
import { Consent } from './screens/Consent';
import { Onboarding } from './screens/Onboarding';
import { trackOpen } from './track';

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

/** The first run: the questionnaire, then hints along the way; neither blocks the app. */
function Start({ user }: { user: User }) {
  const [profile, setProfile] = useState<Profile | null>();
  const [newProgram, setNewProgram] = useState(false);
  // null: no hints, for instance when the profile could not be read.
  const [seen, setSeen] = useState<string[] | null>(null);

  useEffect(() => {
    trackOpen();
    // The default colour is already in place, so a failure here changes nothing.
    getCoachSettings().then(
      (coach) => {
        applyAccent(coach.accent);
        applyBlueCups(coach.blue_cups);
      },
      () => undefined,
    );
    getProfile().then(
      (data) => {
        setSeen(data.hints_seen ?? null);
        setProfile(data);
      },
      () => setProfile(null),
    );
  }, []);

  const remember = useCallback((hints: string[], reset = false) => {
    setSeen((current) => (reset ? hints : [...new Set([...(current ?? []), ...hints])]));
    // Read again: the answers may have changed a moment ago.
    getProfile()
      .then((data) =>
        saveProfile({
          ...data,
          hints_seen: reset ? hints : [...new Set([...(data.hints_seen ?? []), ...hints])],
        }),
      )
      .catch(() => undefined);
  }, []);

  if (profile === undefined) return null;
  if (profile?.onboarded === false) {
    return (
      <Onboarding
        profile={profile}
        onDone={(create) => {
          setNewProgram(create);
          setProfile({ ...profile, onboarded: true });
        }}
      />
    );
  }
  return (
    <>
      <Home user={user} newProgram={newProgram} onReplayHints={() => remember([], true)} />
      {seen && <Coach seen={seen} onSeen={remember} />}
    </>
  );
}

export function App() {
  // Asked once, before anything is loaded: the language is on the device.
  if (!hasChosenLanguage()) return <LanguageChoice />;
  return <Loaded />;
}

function Loaded() {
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
      return state.user.consent_required ? (
        <Consent version={state.user.consent_version} onDone={retry} />
      ) : (
        <Start user={state.user} />
      );
    case 'soon':
      return (
        <main className="screen">
          <h1>{t('soon.title')}</h1>
          <p>{t('soon.text')}</p>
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
