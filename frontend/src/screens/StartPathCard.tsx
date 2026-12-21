import { useCallback, useEffect, useRef, useState } from 'react';

import {
  ackStartPath,
  getCoachSettings,
  getStartPath,
  hideStartPath,
  saveCoachSettings,
  setPathIcon,
  skipPathStep,
  type PathStepId,
  type StartPath,
} from '../api/client';
import { today } from '../format';
import { t } from '../i18n';
import { Icon } from '../icons';
import { addToHome, homeScreenState, onHomeScreenAdded } from '../telegram';
import { track } from '../track';
import { gainKey, titleKey } from './startPath';

interface Props {
  version: number;
}

/** What the newcomer may not guess from the screen: a hint, one at a time. */
const HINTS = ['icon', 'reminder'] as const;
/** Workouts of one exercise before its first review. */
const REVIEW = 6;
const CELEBRATE_MS = 1600;

/** The card on Today for a newcomer: how far the first review is, and at most one hint. */
export function StartPathCard({ version }: Props) {
  const [path, setPath] = useState<StartPath | null>(null);
  const [celebrating, setCelebrating] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const reported = useRef(false);
  const reload = useCallback(() => setAttempt((n) => n + 1), []);

  useEffect(() => {
    let alive = true;
    getStartPath(today()).then(
      async (found) => {
        if (!alive) return;
        if (!found?.steps) {
          setPath(null);
          return;
        }
        setPath(found);
        // What the phone can do is known only here: tell the server once, and look again.
        if (!reported.current) {
          reported.current = true;
          const state = await homeScreenState();
          const listed = found.steps.find((s) => s.id === 'icon')?.state;
          const known =
            (state === 'unsupported' && listed === undefined) ||
            (state === 'added' && listed === 'done') ||
            (state === 'can' && listed !== undefined && listed !== 'done');
          if (!known) {
            await setPathIcon(state).catch(() => undefined);
            if (alive) reload();
            return;
          }
        }
        const milestone = found.celebrate === 'review';
        if (milestone) {
          setCelebrating(true);
          window.setTimeout(() => alive && setCelebrating(false), CELEBRATE_MS);
          track('path_milestone', 'review');
        }
        found.news.forEach((id) => track('path_step_done', id));
        if (found.news.length || found.celebrate) {
          ackStartPath(found.news as PathStepId[], found.celebrate ? [found.celebrate] : []).catch(
            () => undefined,
          );
        }
      },
      () => undefined,
    );
    return () => {
      alive = false;
    };
  }, [version, attempt, reload]);

  useEffect(
    () => onHomeScreenAdded(() => setPathIcon('added').then(reload, () => undefined)),
    [reload],
  );

  if (!path) return null;

  const hint = HINTS.find((id) => {
    const step = path.steps.find((s) => s.id === id);
    return step !== undefined && (step.state === 'next' || step.state === 'ahead');
  });
  const left = Math.min(REVIEW, Math.max(0, path.workouts_to_review));
  const done = path.finished ? REVIEW : REVIEW - left;

  const hide = () => {
    track('path_hide');
    hideStartPath().then(
      () => setPath(null),
      () => undefined,
    );
  };
  const enableReminder = () =>
    getCoachSettings()
      .then((coach) =>
        saveCoachSettings({
          ...coach,
          reminder: true,
          timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
        }),
      )
      .then(reload, () => undefined);
  const act = (id: (typeof HINTS)[number]) => {
    if (id === 'icon') addToHome();
    else if (id === 'reminder') void enableReminder();
  };
  const count = t('path.count', { done: `${done}`, total: `${REVIEW}` });

  return (
    <section className={`card path${celebrating ? ' celebrate' : ''}`} data-coach="path">
      <div className="path-head">
        <h2>{t('path.title')}</h2>
        <span className="path-count">{count}</span>
      </div>
      <ol className="path-bar" role="img" aria-label={count}>
        {Array.from({ length: REVIEW }, (_, i) => (
          <li key={i} className={i < done ? 'step-done' : i === done ? 'step-next' : ''} />
        ))}
      </ol>
      {path.finished ? (
        <div className="path-next">
          <p className="path-message">
            <Icon name="check" />
            <span>{t('path.finishedTitle')}</span>
          </p>
          <button type="button" className="secondary" onClick={hide}>
            {t('path.hide')}
          </button>
        </div>
      ) : (
        <small className="hint">{t('path.waiting', { count: `${left}` })}</small>
      )}
      {!path.finished && hint && (
        <div className="path-next">
          <strong>{t(titleKey(hint))}</strong>
          <small className="hint">{t(gainKey(hint))}</small>
          <div className="path-actions">
            <button type="button" onClick={() => act(hint)}>
              {t(`path.${hint}.action`)}
            </button>
            <button
              type="button"
              className="secondary"
              onClick={() => {
                track('path_skip', hint);
                skipPathStep(hint).then(reload, () => undefined);
              }}
            >
              {t('path.later')}
            </button>
          </div>
        </div>
      )}
    </section>
  );
}
