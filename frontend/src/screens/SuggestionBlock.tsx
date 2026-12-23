import { useState } from 'react';

import {
  keepRange,
  sendEvent,
  setExerciseEvenTargets,
  setPlannedSets,
  type History,
  type Suggestion,
} from '../api/client';
import { Sheet } from '../components';
import { formatDate, formatWeight, paramText, weightText } from '../format';
import { t } from '../i18n';
import { conclusion, isNewWeight, repsText } from './conclusion';
import { teachesEffort } from './effort';
import { lastFull, lastReps } from './beatLast';
import { typeMark } from './SetRow';

type Reason = Suggestion['reasons'][number];

export function reasonText(reason: Reason, suggestion: Suggestion): string {
  const params = Object.fromEntries(
    Object.entries(reason.params).map(([key, value]) => [
      key,
      key === 'day' ? formatDate(value) : paramText(key, value),
    ]),
  );
  // What became of the usual weight is said together with it.
  let code: Parameters<typeof t>[0] = `reason.${reason.code}`;
  const usual = Number(reason.params.usual);
  if (reason.code === 'off_range' && suggestion.weight !== null && suggestion.weight !== usual) {
    code = suggestion.weight < usual ? 'reason.off_range_rest' : 'reason.off_range_more';
  }
  if (reason.code === 'light_week' && reason.weight === usual) code = 'reason.light_week_same';
  if (reason.code === 'top_reached' && reason.params.near) code = 'reason.top_near';
  if (reason.code === 'easy_later' && reason.params.top) code = 'reason.easy_top';
  return t(code, {
    low: `${suggestion.reps_low}`,
    high: `${suggestion.reps_high}`,
    weight: suggestion.weight === null ? '' : formatWeight(suggestion.weight),
    ...params,
  });
}

/** The workouts the advice rests on, usually only the latest one. */
function basis(reasons: Reason[], all: History[]): History[] {
  // Light workouts say nothing about the usual weight.
  const full = all.filter((w) => !w.light_week);
  const history = full.length ? full : all;
  if (reasons.some((r) => r.code === 'missed_twice')) return history.slice(0, 2);
  // The usual weight may have been done earlier than the latest workout; the day is named
  // when the rule knows it.
  const rule = reasons.find((r) => ['off_range', 'proven', 'secure_first'].includes(r.code));
  const usual = Number(rule?.params.usual);
  const source =
    history.find((w) => w.performed_on === rule?.params.day) ??
    history.find((w) => w.sets.some((s) => s.weight === usual));
  return history.filter((w, index) => index === 0 || w === source);
}

const DECLINED = 'plan-question-declined';

function declined(): string[] {
  try {
    return JSON.parse(localStorage.getItem(DECLINED) ?? '[]') as string[];
  } catch {
    return [];
  }
}

/** The plan may as well have what the user does workouts running: fewer sets, or another
 * style (5 × 5, a fixed number of reps growing the weight every time). */
function PlanQuestion({ suggestion, exerciseId }: { suggestion: Suggestion; exerciseId: number }) {
  const fewer = suggestion.reasons.find((r) => r.code === 'sets_short' && r.params.fewer);
  const other = suggestion.reasons.find((r) => r.code === 'other_range');
  const key = fewer
    ? `${exerciseId}:${fewer.params.fewer}`
    : other
      ? `${exerciseId}:${other.params.sets}x${other.params.reps}`
      : '';
  const [state, setState] = useState<'ask' | 'busy' | 'done' | 'kept' | 'no' | 'failed'>(() =>
    declined().includes(key) ? 'no' : 'ask',
  );
  if (!key || state === 'no') return null;
  if (state === 'kept') {
    return (
      <p className="hint">
        {t('hint.otherRangeKept', {
          low: `${suggestion.reps_low}`,
          high: `${suggestion.reps_high}`,
        })}
      </p>
    );
  }
  const words: Record<string, string> = fewer
    ? { done: fewer.params.fewer, sets: fewer.params.sets }
    : {
        sets: other!.params.sets,
        reps: other!.params.reps,
        low: `${suggestion.reps_low}`,
        high: `${suggestion.reps_high}`,
      };
  if (state === 'done') {
    return <p className="hint">{t(fewer ? 'hint.fewerSetsDone' : 'hint.otherRangeDone', words)}</p>;
  }

  const yes = () => {
    setState('busy');
    const saved = fewer
      ? setPlannedSets(exerciseId, Number(fewer.params.fewer))
      : setPlannedSets(exerciseId, Number(other!.params.sets), Number(other!.params.reps));
    saved.then(
      () => setState('done'),
      () => setState('failed'),
    );
  };
  const no = () => {
    localStorage.setItem(DECLINED, JSON.stringify([...declined(), key]));
    if (fewer) {
      setState('no');
      return;
    }
    // The engine has to know: from now on the weight is worked out for the range.
    setState('busy');
    keepRange(exerciseId).then(
      () => setState('kept'),
      () => setState('failed'),
    );
  };
  return (
    <div className="plan-question">
      <p>{t(fewer ? 'hint.fewerSets' : 'hint.otherRange', words)}</p>
      {state === 'failed' && <p className="error">{t('notSaved')}</p>}
      <button type="button" className="choice primary" disabled={state === 'busy'} onClick={yes}>
        <strong>{t(fewer ? 'hint.fewerSetsYes' : 'hint.otherRangeYes', words)}</strong>
      </button>
      <button type="button" className="choice" disabled={state === 'busy'} onClick={no}>
        <strong>{t(fewer ? 'hint.fewerSetsNo' : 'hint.otherRangeNo', words)}</strong>
      </button>
    </div>
  );
}

/** Counted to see whether even targets help; a lost count is no matter. */
const tell = (name: string, exerciseId: number | undefined) =>
  void sendEvent(name, exerciseId === undefined ? undefined : `${exerciseId}`).catch(
    () => undefined,
  );

interface Props {
  suggestion: Suggestion;
  /** Lets the block ask to change the plan of the exercise. */
  exerciseId?: number;
  /** The running workout: the first few of them explain how hard to go. */
  workoutId?: number;
  /** The latest workouts with the exercise, newest first. */
  history?: History[];
  /** Inside a workout the rows below already show the numbers. */
  compact?: boolean;
  /** Advice after a set is on screen: the weight of next time would compete with it. */
  advised?: boolean;
  /** Called once the user went back to the former targets for this exercise. */
  onClassic?: () => void;
  /** A beginner is given a goal that can be won today instead of the way to the next weight. */
  beginner?: boolean;
}

export function SuggestionBlock({
  suggestion,
  exerciseId,
  workoutId,
  history = [],
  compact,
  advised,
  beginner,
  onClassic,
}: Props) {
  const [open, setOpen] = useState(false);
  const [teach] = useState(
    () =>
      suggestion.targets != null &&
      exerciseId !== undefined &&
      teachesEffort(exerciseId, workoutId),
  );
  const [classic, setClassic] = useState<'closed' | 'asked' | 'done' | 'failed'>('closed');
  const { weight, reasons } = suggestion;
  const reps = repsText(suggestion);
  // The warning matters even when "why" is closed.
  const warning = reasons.find((reason) => reason.code === 'injury_warning');
  // Same weight again: the goal for a beginner is one repetition more than last time.
  const { targets } = suggestion;
  const beat =
    beginner && !targets && suggestion.main === 'add_reps'
      ? lastReps(lastFull(history)?.sets, weight)
      : null;

  if (weight === null) {
    return (
      <section className={compact ? 'suggestion compact' : 'suggestion'}>
        <p>{conclusion(suggestion)}</p>
      </section>
    );
  }

  const keep = () => {
    setClassic('closed');
    tell('targets_kept', exerciseId);
  };
  const goBack = () => {
    setExerciseEvenTargets(exerciseId!, false).then(
      () => {
        setClassic('done');
        setOpen(false);
        tell('targets_classic', exerciseId);
        onClassic?.();
      },
      () => setClassic('failed'),
    );
  };

  // With even targets the next weight has its own words, and some conclusions say it already.
  const told =
    targets != null &&
    (targets.mode !== 'grow' ||
      targets.ceiling > suggestion.reps_high ||
      suggestion.options.some((option) => option.choice === 'stuck'));
  // With even targets the goal is built from several workouts: they are the ones to show.
  const rests = targets?.basis.length
    ? history.filter((w) => targets.basis.includes(w.performed_on))
    : basis(reasons, history);

  // Inside a workout it is a link in the line: the button that records must stay on screen.
  const why = (
    <button
      type="button"
      data-coach="why"
      className={compact ? 'link inline' : 'secondary'}
      aria-expanded={open}
      onClick={() => {
        if (!open && suggestion.targets) tell('targets_why_open', exerciseId);
        setOpen(!open);
      }}
    >
      {t('hint.why')}
    </button>
  );

  return (
    <section className={compact ? 'suggestion compact' : 'suggestion'}>
      {!compact && <small>{t('hint.title')}</small>}
      <strong>
        {formatWeight(weight)} × {reps}
      </strong>
      {!compact && <small>{t('hint.sets', { count: `${suggestion.sets}` })}</small>}
      {suggestion.lead_ins.length > 0 && (
        <p>
          {t('hint.leadIns', {
            sets: suggestion.lead_ins
              .map((set) => `${weightText(set.weight)}×${set.reps}`)
              .join(', '),
          })}
        </p>
      )}
      {warning && <p className="error">{reasonText(warning, suggestion)}</p>}
      <p>
        {beat ? t('hint.beatLast', { reps: beat }) : conclusion(suggestion, teach)}
        {compact && <> {why}</>}
      </p>
      {exerciseId !== undefined && <PlanQuestion suggestion={suggestion} exerciseId={exerciseId} />}
      {suggestion.next_weight != null && !advised && !told && !isNewWeight(suggestion) && (
        <p className="next">
          {targets
            ? t(suggestion.sets < 3 ? 'even.nextAll' : 'even.next', {
                next: formatWeight(suggestion.next_weight),
                high: `${targets.ceiling}`,
              })
            : t('hint.next', {
                weight: formatWeight(suggestion.next_weight),
                high: `${suggestion.reps_high}`,
              })}
        </p>
      )}
      {open && (
        <>
          {/* Without a past workout the list is empty: the words say where the weight comes from. */}
          {rests.length === 0 && (
            <p>
              {t(
                reasons.some((r) => r.code === 'first_time_light')
                  ? 'hint.whyFirst'
                  : 'hint.whyNoHistory',
              )}
            </p>
          )}
          {targets?.goal != null && targets.best != null && (
            <p>
              {targets.lowered && `${t('even.whyLowered', { best: `${targets.best}` })} `}
              {t(targets.mode === 'careful' ? 'even.whyCareful' : 'even.why', {
                goal: `${targets.goal}`,
                best: `${targets.best}`,
                weight: formatWeight(weight),
              })}
            </p>
          )}
          {rests.map((workout) => (
            <section key={workout.performed_on} className="past">
              <h3>{formatDate(workout.performed_on)}</h3>
              <ol>
                {workout.sets.map((set, index) => (
                  <li key={index}>
                    <span className="set-type">{typeMark(set.type, index + 1)}</span>
                    <span>
                      {formatWeight(set.weight)} × {set.reps}
                    </span>
                    {set.type !== 'work' && <small>{t(`set.${set.type}`)}</small>}
                  </li>
                ))}
              </ol>
            </section>
          ))}
          {suggestion.scheme === 'pyramid' && <p>{t('hint.pyramid')}</p>}
          {targets && exerciseId !== undefined && (
            <button type="button" className="link quiet" onClick={() => setClassic('asked')}>
              {t('even.classicLink')}
            </button>
          )}
        </>
      )}
      {!compact && why}
      {classic === 'done' && (
        <p className="hint" role="status">
          {t('even.classicDone')}
        </p>
      )}
      {(classic === 'asked' || classic === 'failed') && exerciseId !== undefined && (
        <Sheet title={t('even.sheetTitle')} onClose={keep}>
          {(['even.sheet1', 'even.sheet2', 'even.sheet3'] as const).map((key) => (
            <p key={key}>
              {t(key, {
                base: `${suggestion.reps_high}`,
                high: `${targets?.ceiling ?? suggestion.reps_high}`,
              })}
            </p>
          ))}
          {classic === 'failed' && <p className="error">{t('notSaved')}</p>}
          <button type="button" onClick={keep}>
            {t('even.keep')}
          </button>
          <button type="button" className="secondary" onClick={goBack}>
            {t('even.classic')}
          </button>
        </Sheet>
      )}
    </section>
  );
}
