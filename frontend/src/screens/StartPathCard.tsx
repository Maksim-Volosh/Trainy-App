import { useCallback, useEffect, useRef, useState } from 'react';

import {
  ackStartPath,
  getCoachSettings,
  getStartPath,
  hideStartPath,
  saveCoachSettings,
  setPathIcon,
  skipPathStep,
  startFromZero,
  unskipPathStep,
  type PathMilestone,
  type PathStepId,
  type StartPath,
} from '../api/client';
import { Chips, Sheet } from '../components';
import { today } from '../format';
import { t } from '../i18n';
import { Icon } from '../icons';
import { openKnowledge } from '../knowledge/open';
import { addToHome, homeScreenState, onHomeScreenAdded } from '../telegram';
import { track } from '../track';
import { canSkip, doneKey, gainKey, hasAction, titleKey } from './startPath';

interface Props {
  version: number;
  onPrograms: () => void;
  onImport: () => void;
  onBody: () => void;
}

const rank = (state: string) => (state === 'done' ? 0 : state === 'next' ? 1 : 2);
const MILESTONES: PathMilestone[] = ['base', 'training', 'review'];
const CELEBRATE_MS = 1600;

type Know = 'help' | 'know';

/** One question before the first workout: does the person know the working weight. */
function KnowsWeight() {
  const [picked, setPicked] = useState<Know | null>(null);
  useEffect(() => {
    let alive = true;
    getCoachSettings()
      .then((coach) => {
        const set = coach.first_weight_help;
        if (alive && set !== null && set !== undefined) setPicked(set ? 'help' : 'know');
      })
      .catch(() => undefined);
    return () => {
      alive = false;
    };
  }, []);
  const pick = (value: Know) => {
    setPicked(value);
    getCoachSettings()
      .then((coach) => saveCoachSettings({ ...coach, first_weight_help: value === 'help' }))
      .catch(() => undefined);
  };
  return (
    <div className="path-know">
      <small className="hint">{t('path.know.title')}</small>
      <Chips
        name={t('path.know.title')}
        values={['help', 'know'] as Know[]}
        selected={picked}
        label={(value) => t(`path.know.${value}`)}
        onSelect={pick}
      />
      {picked && <small className="hint">{t(`path.know.${picked}Hint`)}</small>}
    </div>
  );
}

/** The card on Today for a newcomer: the way to the first review and the one step to take now. */
export function StartPathCard({ version, onPrograms, onImport, onBody }: Props) {
  const [path, setPath] = useState<StartPath | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [celebrating, setCelebrating] = useState(false);
  const [open, setOpen] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const reported = useRef(false);
  const reload = useCallback(() => setAttempt((n) => n + 1), []);

  useEffect(() => {
    let alive = true;
    getStartPath(today()).then(
      async (found) => {
        if (!alive) return;
        setPath(found);
        if (!found?.steps) {
          setPath(null);
          return;
        }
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
        const news = found.news as PathStepId[];
        const milestone = found.celebrate as PathMilestone | null;
        if (found.intro && found.done > 1) {
          setMessage(t('path.intro', { done: `${found.done}` }));
        } else if (milestone) {
          setMessage(t(`path.milestone.${milestone}`));
        } else if (news.length) {
          setMessage(t(doneKey(news[news.length - 1])));
        }
        if (milestone) {
          setCelebrating(true);
          window.setTimeout(() => alive && setCelebrating(false), CELEBRATE_MS);
          track('path_milestone', milestone);
        }
        news.forEach((id) => track('path_step_done', id));
        if (news.length || milestone) {
          ackStartPath(news, milestone ? [milestone] : []).catch(() => undefined);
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

  const hide = () => {
    track('path_hide');
    setOpen(false);
    hideStartPath().then(
      () => setPath(null),
      () => undefined,
    );
  };
  const skip = (id: PathStepId) => {
    track('path_skip', id);
    skipPathStep(id).then(reload, () => undefined);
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
  const act = (id: PathStepId) => {
    if (id === 'profile') onBody();
    else if (id === 'program') onPrograms();
    else if (id === 'history') onImport();
    else if (id === 'icon') addToHome();
    else if (id === 'article') openKnowledge();
    else if (id === 'reminder') void enableReminder();
  };

  const next = path.next_id as PathStepId | null;
  const count = t('path.count', { done: `${path.done}`, total: `${path.total}` });

  return (
    <section className={`card path${celebrating ? ' celebrate' : ''}`} data-coach="path">
      <div className="path-head">
        <h2>{t('path.title')}</h2>
        <button type="button" className="path-count" onClick={() => setOpen(true)}>
          <span>{count}</span>
          <Icon name="chevronRight" />
        </button>
      </div>
      <ol className="path-bar" role="img" aria-label={count}>
        {[...path.steps]
          .sort((a, b) => rank(a.state) - rank(b.state))
          .map((step) => (
            <li key={step.id} className={`step-${step.state}`} />
          ))}
      </ol>
      {message && (
        <p className="path-message" role="status">
          <Icon name="check" />
          <span>{message}</span>
        </p>
      )}
      {path.finished ? (
        <div className="path-next">
          <strong>{t('path.finishedTitle')}</strong>
          <small className="hint">{t('path.finishedGain')}</small>
          <button type="button" className="secondary" onClick={hide}>
            {t('path.hide')}
          </button>
        </div>
      ) : next ? (
        <div className="path-next">
          <strong>{t(titleKey(next))}</strong>
          <small className="hint">{t(gainKey(next))}</small>
          {next === 'first_workout' && <KnowsWeight />}
          {hasAction(next) && (
            <div className="path-actions">
              <button type="button" onClick={() => act(next)}>
                {t(`path.${next as ActionStep}.action`)}
              </button>
              {next === 'history' && (
                <button
                  type="button"
                  className="secondary"
                  onClick={() => startFromZero().then(reload, () => undefined)}
                >
                  {t('path.fromZero')}
                </button>
              )}
              {canSkip(next) && (
                <button type="button" className="secondary" onClick={() => skip(next)}>
                  {t('path.later')}
                </button>
              )}
            </div>
          )}
        </div>
      ) : (
        <div className="path-next">
          <strong>{t('path.waiting', { count: `${path.workouts_to_review}` })}</strong>
          <small className="hint">{t('path.waitingGain')}</small>
        </div>
      )}
      {open && (
        <Sheet title={t('path.title')} onClose={() => setOpen(false)}>
          {MILESTONES.map((milestone) => (
            <section key={milestone} className="path-group">
              <h3 className="path-stage">{t(`path.stage.${milestone}`)}</h3>
              <ul className="path-list">
                {path.steps
                  .filter((step) => step.milestone === milestone)
                  .map((step) => {
                    const id = step.id as PathStepId;
                    const skipped = step.state === 'skipped';
                    const finished = step.state === 'done';
                    const press = () => {
                      if (finished) return;
                      if (skipped) {
                        unskipPathStep(id).then(reload, () => undefined);
                        return;
                      }
                      setOpen(false);
                      if (hasAction(id)) act(id);
                    };
                    return (
                      <li key={id} className={`step-${step.state}`}>
                        <button
                          type="button"
                          className="path-row"
                          disabled={finished}
                          onClick={press}
                        >
                          <span className="path-tick" aria-hidden="true">
                            {finished && <Icon name="check" />}
                          </span>
                          <span className="path-text">
                            <span>{t(titleKey(id))}</span>
                            <small className="hint">
                              {skipped ? t('path.skippedMark') : t(gainKey(id))}
                            </small>
                          </span>
                          {!finished && (
                            <span className="chevron" aria-hidden="true">
                              {skipped ? t('path.back') : <Icon name="chevronRight" />}
                            </span>
                          )}
                        </button>
                      </li>
                    );
                  })}
              </ul>
            </section>
          ))}
          <button type="button" className="secondary" onClick={hide}>
            {t('path.hide')}
          </button>
        </Sheet>
      )}
    </section>
  );
}

type ActionStep = Extract<
  PathStepId,
  'profile' | 'program' | 'history' | 'icon' | 'article' | 'reminder'
>;
