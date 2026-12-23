import { useEffect, useRef, useState } from 'react';

import {
  getExercise,
  answerLimit,
  getCoachSettings,
  getLimits,
  getReplacements,
  saveCoachSettings,
  type Hardship,
  type Warmup,
  saveExerciseSettings,
  sendEvent,
  type Area,
  type LoggedSet,
  type Replacement,
  type ReplaceReason,
  type Suggestion,
  type SetValues,
  type WorkoutExercise,
} from '../api/client';
import { Thumb } from '../animations/ExerciseVideo';
import { Chips, Sheet } from '../components';
import { RecordCelebration } from '../RecordCelebration';
import { RecordMark } from '../RecordMark';
import {
  formatClock,
  formatNumber,
  formatWeight,
  paramText,
  parseNumber,
  today,
  weightText,
} from '../format';
import { options, t } from '../i18n';
import { notify } from '../notify';
import { confirm, haptic } from '../telegram';
import { getUnit, STEP_CHOICES, stepFromDisplay } from '../units';
import { beatLast, beatText, lastFull } from './beatLast';
import { fieldKg, SetEntry, toFieldText, typeMark, type Fields } from './SetRow';
import { offeredWouldBe } from './conclusion';
import { verdictLines } from './verdict';
import { HardshipSheet, hardshipName } from './Hardship';
import { PainSheet, painText } from './Pain';
import { SuggestionBlock } from './SuggestionBlock';
import { moved, useDragOrder, type RowProps } from './useDragOrder';
import { useSetQueue, type Edit } from './useSetQueue';
import { Icon } from '../icons';

const RESERVES = [0, 1, 2, 3, 4];
const PAIR_RESTS = [90, 120, 150, 180];

const reserveLabel = (value: number) => (value === 4 ? '4+' : `${value}`);

function toValues(fields: Fields): Pick<SetValues, 'type' | 'weight' | 'reps'> | null {
  const weight = fieldKg(fields.weight);
  const reps = parseNumber(fields.reps);
  if (weight === null || reps === null || reps < 0 || !Number.isInteger(reps)) return null;
  return { type: fields.type, weight, reps };
}

export interface ExerciseActions {
  log: (values: SetValues, nextIsDrop: boolean, key: string) => Promise<boolean>;
  update: (setId: number, values: SetValues) => void;
  remove: (setId: number) => Promise<boolean>;
  reorder: (setIds: number[]) => void;
  removeExercise: (reason?: Hardship) => void;
  ease: (reason: Hardship, sets?: number) => void;
  /** The warm-up of the exercise for this and the next workouts; null is the full one. */
  warmup: (mode: Warmup | null) => void;
  replace: (exerciseId: number, reason: ReplaceReason) => void;
  pickReplacement: (reason: ReplaceReason) => void;
  skipRest: () => void;
  restMore: () => void;
  reportPain: (area: Area) => Promise<boolean>;
  /** No more sets of this exercise today. */
  stop: (reason?: Hardship) => void;
  /** Pair with the next exercise, or split the pair. */
  superset: (withNext: boolean) => void;
  reload: () => void;
  open: () => void;
  history: () => void;
}

interface Props {
  /** A workout of a light week. */
  light: boolean;
  workoutId: number;
  /** The other exercise of the superset. */
  partner?: WorkoutExercise;
  /** There is an exercise after this one to pair with. */
  hasNext: boolean;
  /** One of the last two exercises of the workout: tiredness speaks for a lighter weight. */
  nearEnd?: boolean;
  /** Left out of a program day it is a skip; in a free workout it is just removed. */
  fromProgram: boolean;
  pairRest: number | null;
  onPairRest: (seconds: number) => void;
  item: WorkoutExercise;
  active: boolean;
  /** Ask how many repetitions were left; the user may switch this off. */
  askReserve: boolean;
  /** A beginner sees a goal that can be won today. */
  beginner?: boolean;
  /** Explain the question about the reserve. */
  reserveHint?: boolean;
  actions: ExerciseActions;
  /** Set when there is somewhere to go after the last set. */
  onNext?: () => void;
  /** Opens the choice of a replacement at once, for the reason named on the home screen. */
  startReplacing?: ReplaceReason;
}

/** A set that was pressed but not yet confirmed by the server. */
interface Pending {
  key: string;
  values: SetValues;
  failed: boolean;
}

type SetKind = Fields['type'];

/** Nothing left means a maximum set; any other answer makes it an ordinary one again. */
function withReserve(
  type: SetKind,
  value: number | null,
): { type: SetKind; reserve: number | null } {
  if (value === 0 && type === 'work') return { type: 'failure', reserve: 0 };
  if (type === 'failure') return { type: 'work', reserve: value };
  return { type, reserve: value };
}

function Reserve(props: {
  value: number | null;
  hint?: boolean;
  onChange: (value: number | null) => void;
}) {
  return (
    <div className="reserve" data-coach="reserve">
      <small>{t('workout.couldStill')}</small>
      <Chips
        name={t('workout.reserve')}
        values={RESERVES}
        selected={props.value}
        label={reserveLabel}
        onSelect={(value) => props.onChange(value === props.value ? null : value)}
      />
      {props.hint && <small>{t('workout.reserveAsk')}</small>}
    </div>
  );
}

/** Heavier than the last working weight by half or more, or less than half of it. */
export const UNLIKELY_HEAVIER = 1.5;
export const UNLIKELY_LIGHTER = 0.5;

export function unlikelyWeight(
  values: Pick<SetValues, 'type' | 'weight'>,
  before: number | null | undefined,
  weightType: WorkoutExercise['weight_type'],
): boolean {
  if (before == null || before <= 0 || weightType === 'assisted') return false;
  // Without the added weight is a choice, not a typo.
  if (weightType === 'added' && values.weight === 0) return false;
  if (values.type === 'warmup' || values.type === 'drop') return false;
  return values.weight >= before * UNLIKELY_HEAVIER || values.weight < before * UNLIKELY_LIGHTER;
}

const ADDS_WEIGHT: readonly string[] = ['top_reached', 'all_done', 'too_easy', 'far_above'];
const ADAPTING: readonly string[] = ['new_weight_again', 'missed_growing'];

/** Every set at the top: the next weight is promised only when the server says it will be. */
function topText(next: WorkoutExercise['next_time'], reps: string): string {
  if (next?.code === 'raise') return t('workout.topReached', { reps });
  if (next?.code === 'limit') {
    return t('workout.topLimit', { reps, weight: formatWeight(next.weight) });
  }
  if (next?.code === 'big_step' && next.top != null && next.heavier != null) {
    return t('workout.topBigStep', {
      reps,
      weight: formatWeight(next.heavier),
      top: `${next.top}`,
    });
  }
  if (next?.code === 'pain') return t('workout.topPain', { reps });
  return t('workout.topHold', { reps });
}

/** What is said when every planned set is done; a new weight gets its own words. */
export function doneText(item: WorkoutExercise, topReached: boolean, light = false): string {
  // Nothing is added after a light week, so nothing is said about the next weight.
  if (light) return t('workout.allDone');
  const plan = item.plan;
  if (topReached && plan) return topText(item.next_time, `${plan.reps_high}`);
  const suggestion = item.suggestion;
  const weight = suggestion?.weight;
  if (!plan || plan.scheme !== 'straight' || !suggestion || weight == null) {
    return t('workout.allDone');
  }
  const first =
    ADDS_WEIGHT.includes(suggestion.main) &&
    suggestion.previous_weight != null &&
    weight > suggestion.previous_weight;
  if (!first && !ADAPTING.includes(suggestion.main)) return t('workout.allDone');
  const tried = item.sets
    .filter((s) => (s.type === 'work' || s.type === 'failure') && s.weight === weight)
    .slice(0, plan.sets);
  const shown = { weight: formatWeight(weight), high: `${plan.reps_high}` };
  if (tried.length >= plan.sets && tried.every((s) => s.reps >= plan.reps_low)) {
    return t('workout.newWeightTaken', shown);
  }
  return first ? t('workout.newWeightFirst', shown) : t('workout.allDone');
}

function reachedTop(item: WorkoutExercise): boolean {
  const plan = item.plan;
  if (!plan || plan.scheme !== 'straight') return false;
  const work = item.sets.filter((s) => s.type === 'work' || s.type === 'failure');
  if (work.length < plan.sets) return false;
  const top = Math.max(...work.map((s) => s.weight));
  const atTop = work.filter((s) => s.weight === top);
  return atTop.length >= plan.sets && atTop.every((s) => s.reps >= plan.reps_high);
}

function SetText({ values }: { values: SetValues }) {
  return (
    <>
      {formatWeight(values.weight)} × {values.reps}
      {values.type === 'failure' ? (
        <small>{t('set.failure')}</small>
      ) : (
        values.reps_in_reserve != null && (
          <small>
            {t('workout.reserve')} {reserveLabel(values.reps_in_reserve)}
          </small>
        )
      )}
    </>
  );
}

function DoneSet(props: {
  set: LoggedSet;
  number: number;
  item: WorkoutExercise;
  actions: ExerciseActions;
  /** Lets the folded row be held and moved. */
  drag?: RowProps;
  /** One set is open at a time, done or not. */
  open: boolean;
  onOpen: () => void;
  onClose: () => void;
  onDelete: () => void;
}) {
  const { set, number, actions } = props;
  const [fields, setFields] = useState<Fields>();
  const [reserve, setReserve] = useState<number | null>(null);
  const [note, setNote] = useState('');
  const values: SetValues = {
    type: set.type,
    weight: set.weight,
    reps: set.reps,
    reps_in_reserve: set.reps_in_reserve,
    note: set.note,
    timed: set.timed,
  };

  if (props.open && fields) {
    const edited = toValues(fields);
    return (
      <li className="set-edit">
        <SetEntry
          number={number}
          fields={fields}
          item={props.item}
          onChange={(change) => setFields({ ...fields, ...change })}
        />
        <Reserve
          value={fields.type === 'failure' ? 0 : reserve}
          onChange={(value) => {
            const next = withReserve(fields.type, value);
            setReserve(next.reserve);
            setFields({ ...fields, type: next.type });
          }}
        />
        <textarea
          className="set-note"
          rows={2}
          aria-label={t('workout.setNote')}
          placeholder={t('workout.setNoteHint')}
          value={note}
          maxLength={500}
          onChange={(event) => setNote(event.target.value)}
        />
        <button
          type="button"
          disabled={!edited}
          onClick={() => {
            actions.update(set.id, {
              ...values,
              ...edited,
              reps_in_reserve: edited?.type === 'work' ? reserve : null,
              note: note.trim() || null,
            });
            props.onClose();
          }}
        >
          {t('save')}
        </button>
        <button type="button" className="secondary" onClick={props.onClose}>
          {t('workout.cancel')}
        </button>
        <button type="button" className="link danger" onClick={props.onDelete}>
          {t('workout.deleteSet')}
        </button>
      </li>
    );
  }

  return (
    <li {...props.drag}>
      <button
        type="button"
        className="set-done"
        onClick={() => {
          setNote(set.note ?? '');
          setReserve(set.reps_in_reserve);
          setFields({ type: set.type, weight: toFieldText(set.weight), reps: `${set.reps}` });
          props.onOpen();
        }}
      >
        <span className="set-type done">{typeMark(set.type, number)}</span>
        <span>
          <SetText values={values} />
        </span>
        {/* The tap opens the whole set, and the note is there to read and to correct. */}
        {set.note && (
          <span className="note-mark" role="img" aria-label={t('workout.setNote')}>
            <Icon name="note" />
          </span>
        )}
        {set.record && <RecordMark record={set.record} set={set} />}
      </button>
      {set.record?.form_returned && <p className="form-back">{t('workout.formBack')}</p>}
    </li>
  );
}

/** A bar that is too heavy: only the dumbbell lifts for the same muscles are offered. */
function DumbbellSheet(props: {
  workoutId: number;
  itemId: number;
  actions: ExerciseActions;
  onClose: () => void;
}) {
  const [similar, setSimilar] = useState<Replacement[]>();
  const { workoutId, itemId } = props;
  useEffect(() => {
    getReplacements(workoutId, itemId, 'dumbbell').then(setSimilar, () => setSimilar([]));
  }, [workoutId, itemId]);

  return (
    <Sheet title={t('dumbbells.title')} onClose={props.onClose}>
      <p>{t('dumbbells.text')}</p>
      {similar?.length === 0 && <p className="hint">{t('dumbbells.none')}</p>}
      {similar?.map((exercise) => (
        <button
          key={exercise.id}
          type="button"
          className="item"
          onClick={() => {
            props.actions.replace(exercise.id, 'preference');
            props.onClose();
          }}
        >
          <Thumb slug={exercise.slug ?? null} image={exercise.image} />
          <span>{exercise.name}</span>
        </button>
      ))}
      <button
        type="button"
        className="secondary"
        onClick={() => {
          props.actions.pickReplacement('preference');
          props.onClose();
        }}
      >
        {t('replace.library')}
      </button>
    </Sheet>
  );
}

function ReplacePanel(props: {
  workoutId: number;
  itemId: number;
  actions: ExerciseActions;
  /** Set when the way here already said why. */
  initial: ReplaceReason | null;
  onPain: () => void;
  onClose: () => void;
}) {
  const [reason, setReason] = useState<ReplaceReason | null>(props.initial);
  const [similar, setSimilar] = useState<Replacement[]>();

  const { workoutId, itemId } = props;
  useEffect(() => {
    getReplacements(workoutId, itemId).then(setSimilar, () => setSimilar([]));
  }, [workoutId, itemId]);
  // Discomfort is about pain: it is asked about first.
  const choose = (value: ReplaceReason) =>
    value === 'discomfort' ? props.onPain() : setReason(value);

  return (
    <Sheet title={t(props.initial ? 'replace.pick' : 'replace.title')} onClose={props.onClose}>
      {/* The way here may already have said why: then only the list is shown. */}
      {!props.initial && (
        <Chips
          name={t('replace.title')}
          values={options<ReplaceReason>('replaceReason')}
          selected={reason}
          label={(value) => t(`replaceReason.${value}`)}
          onSelect={choose}
        />
      )}
      {!props.initial && reason === 'discomfort' && <p className="error">{t('replace.pain')}</p>}
      {reason && similar && (
        <>
          {similar.length === 0 && <p className="hint">{t('replace.none')}</p>}
          {similar.map((exercise) => (
            <button
              key={exercise.id}
              type="button"
              className="item"
              onClick={() => {
                props.actions.replace(exercise.id, reason);
                props.onClose();
              }}
            >
              <Thumb slug={exercise.slug ?? null} image={exercise.image} />
              <span>
                {exercise.name}
                {exercise.is_done && <small>{t('replace.done')}</small>}
              </span>
            </button>
          ))}
          <button
            type="button"
            className="secondary"
            onClick={() => {
              props.actions.pickReplacement(reason);
              props.onClose();
            }}
          >
            {t('replace.library')}
          </button>
        </>
      )}
    </Sheet>
  );
}

/** The smallest change of weight, chosen where it is noticed: in front of the machine. */
function StepSheet(props: { item: WorkoutExercise; onSaved: () => void; onClose: () => void }) {
  const [own, setOwn] = useState('');
  const [failed, setFailed] = useState(false);
  const custom = parseNumber(own);
  const valid =
    custom !== null && custom > 0 && stepFromDisplay(custom) > 0 && stepFromDisplay(custom) <= 50;

  const save = async (step: number) => {
    const id = props.item.exercise_id;
    try {
      const exercise = await getExercise(id, today());
      await saveExerciseSettings(id, { ...exercise.settings, step });
      props.onSaved();
      props.onClose();
    } catch {
      setFailed(true);
    }
  };

  return (
    <Sheet title={t('step.title')} onClose={props.onClose}>
      <p className="hint">{t('step.text')}</p>
      <div className="chips">
        {STEP_CHOICES[getUnit()].map((value) => (
          <button
            key={value}
            type="button"
            className="chip"
            aria-pressed={props.item.step === stepFromDisplay(value)}
            onClick={() => void save(stepFromDisplay(value))}
          >
            {formatNumber(value)}
          </button>
        ))}
      </div>
      <input
        aria-label={t('step.own')}
        placeholder={t('step.own')}
        inputMode="decimal"
        value={own}
        onChange={(event) => setOwn(event.target.value)}
      />
      <button type="button" disabled={!valid} onClick={() => void save(stepFromDisplay(custom!))}>
        {t('save')}
      </button>
      {failed && <p className="error">{t('workout.failed')}</p>}
    </Sheet>
  );
}

interface Offer {
  label: string;
  weight: number;
  /** Set when one answer is advised; otherwise the chosen one is marked. */
  role?: 'primary' | 'secondary';
}

/** The lighter weight offered after a drop in reps, if there is one. */
function tiredOffer(item: WorkoutExercise): number | null {
  const adjustment = item.adjustment;
  const lighter = adjustment?.params.lighter;
  if (adjustment?.code !== 'rest_more' && adjustment?.code !== 'enough_for_today') return null;
  return lighter === undefined ? null : Number(lighter);
}

/** Other weights than the one filled in: after an easy workout, or after an easy set. */
function offersFor(item: WorkoutExercise): Offer[] {
  const { suggestion, adjustment } = item;
  if (adjustment?.code === 'probe_up' && adjustment.weight !== null) {
    const stay = Number(adjustment.params.from);
    return [
      {
        label: t('workout.take', { weight: formatWeight(adjustment.weight) }),
        weight: adjustment.weight,
        role: 'primary',
      },
      {
        label: t('workout.keep', { weight: formatWeight(stay) }),
        weight: stay,
        role: 'secondary',
      },
    ];
  }
  const lighter = adjustment?.params.lighter;
  if (
    (adjustment?.code === 'rest_more' || adjustment?.code === 'enough_for_today') &&
    adjustment.weight !== null &&
    lighter !== undefined
  ) {
    // Lighter weights are only offered; the weight stays until one is taken.
    const lighter2 = adjustment.params.lighter2;
    return [
      {
        label: t('workout.take', { weight: formatWeight(Number(lighter)) }),
        weight: Number(lighter),
      },
      ...(lighter2 === undefined
        ? []
        : [
            {
              label: t('workout.take', { weight: formatWeight(Number(lighter2)) }),
              weight: Number(lighter2),
            },
          ]),
      {
        label: t('workout.keep', { weight: formatWeight(adjustment.weight) }),
        weight: adjustment.weight,
      },
    ];
  }
  if (adjustment?.code === 'offer_more' && adjustment.weight !== null) {
    const offers = [
      {
        label: t('workout.take', { weight: formatWeight(adjustment.weight) }),
        weight: adjustment.weight,
      },
    ];
    // The weight of the set just done is the one to stay with.
    const keep = adjustment.weight - Number(adjustment.params.step);
    offers.push({ label: t('workout.keep', { weight: formatWeight(keep) }), weight: keep });
    const careful = Number(adjustment.params.careful);
    if (careful) {
      offers.splice(1, 0, {
        label: t('offer.careful', { weight: formatWeight(careful) }),
        weight: careful,
      });
    }
    const bold = Number(adjustment.params.bold);
    if (bold) {
      offers.push({ label: t('offer.bold', { weight: formatWeight(bold) }), weight: bold });
    }
    return offers;
  }
  // The choice belongs to the start of the exercise.
  if (!suggestion || suggestion.weight === null || item.sets.length) return [];
  const wouldBe = offeredWouldBe(suggestion);
  if (wouldBe !== null) {
    return [{ label: t('workout.take', { weight: formatWeight(wouldBe) }), weight: wouldBe }];
  }
  return suggestion.options.flatMap((option) => {
    const weight = formatWeight(suggestion.weight!);
    const other = formatWeight(option.weight);
    const [first, second] = {
      bold: [t('offer.careful', { weight }), t('offer.bold', { weight: other })],
      weight: [
        t('offer.reps', { reps: `${suggestion.reps_high}` }),
        t('offer.weight', { weight: other }),
      ],
      careful: [t('offer.bold', { weight }), t('offer.careful', { weight: other })],
      strength: [t('offer.usual', { weight }), t('offer.strength', { weight: other })],
      stuck: [t('offer.stay', { weight }), t('offer.try', { weight: other })],
    }[option.choice];
    return [
      { label: first, weight: suggestion.weight! },
      { label: second, weight: option.weight },
    ];
  });
}

/** More weight taken instead of more repetitions: the usual range is back at once. */
function withTakenWeight(suggestion: Suggestion, weight: number | null): Suggestion {
  const heavier = suggestion.options.find(
    (o) => (o.choice === 'weight' || o.choice === 'stuck') && o.weight === weight,
  );
  if (!heavier) return suggestion;
  const { targets } = suggestion;
  return {
    ...suggestion,
    // Nothing was done with the new weight yet: every set starts from the bottom.
    targets: targets && {
      ...targets,
      mode: 'new',
      reps: targets.reps.map(() => suggestion.reps_low),
      ceiling: suggestion.reps_high,
      goal: null,
      best: null,
      basis: [],
      lowered: false,
      filled: false,
      open_last: true,
      stale: 0,
      stalled: 0,
      near_top: false,
    },
    weight: heavier.weight,
    main: 'took_weight',
    reps_high: heavier.reps_high ?? suggestion.reps_high,
    reasons: [
      ...suggestion.reasons,
      { rule: 'double_progression', code: 'took_weight', weight: heavier.weight, params: {} },
    ],
  };
}

export function ExerciseBlock(props: Props) {
  const { workoutId, item, active, actions, partner } = props;
  const [sheet, setSheet] = useState<
    'more' | 'replace' | 'dumbbells' | 'step' | 'pain' | 'drop' | 'warmup' | null
  >(props.startReplacing ? 'replace' : null);
  const [why, setWhy] = useState<ReplaceReason | null>(props.startReplacing ?? null);
  // The suggestion of more rest before the last set was answered here.
  const [offerHandled, setOfferHandled] = useState(false);
  const answerOffer = (turnOn: boolean) => {
    setOfferHandled(true);
    void getCoachSettings()
      .then((coach) =>
        saveCoachSettings(
          turnOn ? { ...coach, last_set_rest: true } : { ...coach, last_set_rest_declined: true },
        ),
      )
      .catch(() => setOfferHandled(false));
  };
  // The most to lift after "make it easier".
  const [eased, setEased] = useState<number | null>(null);
  const sets = useSetQueue(workoutId, item.id, item.exercise_id);
  // A recorded set being corrected: the one being filled in folds meanwhile.
  const [editing, setEditing] = useState<number | null>(null);
  // A weight taken from an offer, for the sets still to do.
  const [chosen, setChosen] = useState<number | null>(null);
  // Near the end of the workout the lighter weight after a drop is put in at once;
  // «keep» takes the former one back.
  const chosenWeight = chosen ?? (props.nearEnd ? tiredOffer(item) : null);
  const [pending, setPending] = useState<Pending[]>([]);
  // An unusual weight was confirmed: not asked again in this workout.
  const [weightChecked, setWeightChecked] = useState(false);
  // The future set that was tapped: it can be taken away.
  const [picked, setPicked] = useState<string | null>(null);
  // The number of sets the longer rest was taken after: the button is for once.
  const [rested, setRested] = useState<number | null>(null);

  const done = item.sets;
  // Every planned set at the heaviest weight reached the top of the range: the weight grows next time.
  const topReached = reachedTop(item);
  const waiting = pending.filter((p) => !done.some((s) => s.client_key === p.key));
  const lastValues = waiting.at(-1)?.values ?? done.at(-1);
  const fallback = {
    weight:
      lastValues?.weight ?? item.suggestion?.weight ?? (item.weight_type === 'added' ? 0 : null),
    reps: lastValues?.reps ?? item.plan?.reps_low ?? 8,
  };
  const planned = active ? item.planned.slice(waiting.length) : [];
  const recorded = done.length + waiting.length;
  // The recorded rows push the next set down: bring it back above the rest timer.
  const entry = useRef<HTMLDivElement>(null);
  const seenRecorded = useRef(recorded);
  useEffect(() => {
    if (recorded > seenRecorded.current) {
      entry.current?.scrollIntoView?.({ block: 'nearest', behavior: 'smooth' });
    }
    seenRecorded.current = recorded;
  }, [recorded]);
  const count = active ? planned.length || (recorded ? 0 : 1) : 0;
  // Every planned set is done and the repetitions are more than last time: a quiet line and a buzz.
  // A praise for one more than last time would argue with the targets and their verdict.
  const beat =
    active && count === 0 && !props.light && !item.suggestion?.targets
      ? beatLast(item.sets, lastFull(item.recent)?.sets)
      : null;
  const judged = item.verdict ? verdictLines(item.verdict) : null;
  // «Все подходы сделаны» gives way to the praise; words about the next weight stay above it.
  const finished = judged?.text ?? doneText(item, topReached, props.light);
  const toldMore = finished !== t('workout.allDone');
  const seenSets = useRef(item.sets.length);
  useEffect(() => {
    // Only for the set that was just recorded here, not for a finished exercise that is opened.
    if ((beat || judged?.praise) && item.sets.length > seenSets.current) haptic('success');
    seenSets.current = item.sets.length;
  }, [beat, judged?.praise, item.sets.length]);
  const ids = sets.queue ?? Array.from({ length: count }, (_, index) => `s${recorded + index + 1}`);
  const advice = item.suggestion && withTakenWeight(item.suggestion, chosenWeight);
  // Until the server has the set, the next ones repeat it here: the gym may be offline.
  const sent = waiting.at(-1)?.values;
  const sentWork =
    sent && item.plan?.scheme === 'straight' && (sent.type === 'work' || sent.type === 'failure')
      ? sent
      : null;
  // With even targets the sets left keep their own goals; only the weight follows the one sent.
  const targets = item.suggestion?.targets;
  const repeated =
    sentWork && !targets
      ? { weight: sentWork.weight, reps: Math.max(sentWork.reps, item.plan!.reps_low) }
      : null;
  const working = planned.at(-1)?.weight;
  let fromPlan = 0;
  const rows = ids.map((id) => {
    const edit: Edit = sets.edits[id] ?? {};
    // A row with its own numbers takes nothing from the plan.
    const own = edit.weight !== undefined && edit.reps !== undefined;
    // A row that has been given its place keeps it, whatever is taken away or moved around it.
    const place = edit.slot ?? fromPlan;
    const base =
      edit.slot !== undefined
        ? (planned[edit.slot] ?? planned.at(-1) ?? fallback)
        : (repeated ?? planned[own ? fromPlan : fromPlan++] ?? planned.at(-1) ?? fallback);
    // An offered weight replaces the working one, not the light sets before it.
    const offered =
      chosenWeight !== null && base.weight === (repeated?.weight ?? working ?? base.weight);
    // Reps done with another weight say nothing: a new one starts from the bottom.
    const anew = offered && chosenWeight !== base.weight && item.plan;
    const followed =
      targets && sentWork && !('type' in base && base.type === 'warmup') ? sentWork.weight : null;
    const filled = offered ? chosenWeight : (followed ?? base.weight ?? fallback.weight);
    const capped = eased !== null && filled !== null ? Math.min(filled, eased) : filled;
    return {
      id,
      place,
      // The goal of the even targets is the least; own numbers are exact.
      openTo: edit.reps === undefined && 'open_to' in base ? base.open_to : null,
      reserve: edit.reserve ?? null,
      fields: {
        // Warm-up sets come planned as such; anything else starts as a working set.
        type: edit.type ?? ('type' in base ? base.type : ('work' as const)),
        weight: edit.weight ?? toFieldText(capped),
        reps: edit.reps ?? `${anew ? item.plan!.reps_low : base.reps}`,
      },
    };
  });
  // Only the next set is filled in; the others are named under it.
  const current = rows[0];
  const correcting = done.some((set) => set.id === editing);
  const left = correcting ? rows : rows.slice(1);

  const workDone = [...done, ...waiting.map((p) => p.values)].filter(
    (s) => s.type === 'work' || s.type === 'failure',
  ).length;
  // Nothing heavier is offered where it hurt.
  const offers = item.pain || eased !== null ? [] : offersFor(item);
  const take = (weight: number) => {
    const options = item.suggestion?.options ?? [];
    if (options.some((o) => o.choice === 'stuck' && o.weight === weight)) {
      void sendEvent('stuck_taken', `${item.exercise_id}`).catch(() => undefined);
    }
    setChosen(weight);
    sets.forgetValues();
  };
  const taken = (offer: Offer) => current?.fields.weight === toFieldText(offer.weight);
  // One offer is gone once taken; of two, the chosen one stays marked.
  const shown = offers.length === 1 && taken(offers[0]) ? [] : offers;

  const send = async (entry: Pending) => {
    setPending((list) => [...list.filter((p) => p.key !== entry.key), { ...entry, failed: false }]);
    const stored = await actions.log(entry.values, false, entry.key);
    // A stored set comes from the server from now on; kept here it would come back
    // after being deleted.
    setPending((list) =>
      stored
        ? list.filter((p) => p.key !== entry.key)
        : list.map((p) => (p.key === entry.key ? { ...p, failed: true } : p)),
    );
  };

  const log = async ({ id, fields, reserve }: (typeof rows)[number]) => {
    const values = toValues(fields);
    if (!values) return;
    // A weight far from the last working one is most likely a typo: asked once a workout.
    const before = item.suggestion?.previous_weight;
    if (!weightChecked && unlikelyWeight(values, before, item.weight_type)) {
      const sure = await confirm(
        t('workout.weightCheck', {
          weight: formatWeight(values.weight),
          before: formatWeight(before!),
        }),
      );
      if (!sure) return;
      setWeightChecked(true);
    }
    // The row is shown as done at once; the same key makes repeating safe.
    void send({
      key: crypto.randomUUID(),
      values: {
        ...values,
        reps_in_reserve: values.type === 'work' ? reserve : null,
        note: null,
        timed: false,
      },
      failed: false,
    });
    sets.drop(id, sets.queue && ids.filter((row) => row !== id));
    setChosen(null);
  };

  const change = (id: string, update: Edit) => {
    // A drop set is done without a break.
    if (update.type === 'drop') actions.skipRest();
    if ('reserve' in update) {
      const type = rows.find((row) => row.id === id)?.fields.type ?? 'work';
      const next = withReserve(type, update.reserve ?? null);
      sets.edit(id, { ...update, reserve: next.reserve, type: next.type });
      return;
    }
    sets.edit(id, update);
  };

  const addSet = () => {
    const id = crypto.randomUUID();
    pinPlaces();
    // A set added is one more like the working ones, not the next warm-up of the plan.
    const working = planned.map((set) => ('type' in set ? set.type : 'work')).lastIndexOf('work');
    sets.edit(id, { type: 'work', ...(working >= 0 ? { slot: working } : {}) });
    sets.arrange([...ids, id]);
  };

  // The new order is shown at once; the server's answer confirms it.
  const [order, setOrder] = useState<number[]>();
  const place = (set: LoggedSet) => {
    const at = order?.indexOf(set.id) ?? -1;
    return at < 0 ? Number.MAX_SAFE_INTEGER : at;
  };
  const sorted = order ? [...done].sort((a, b) => place(a) - place(b)) : done;
  const dragDone = useDragOrder((from, to) => {
    // Sets still being sent follow the stored ones and stay there.
    const ids = moved(
      sorted.map((set) => set.id),
      from,
      Math.min(to, sorted.length - 1),
    );
    setOrder(ids);
    actions.reorder(ids);
  });

  /** Every row keeps the place in the plan it has now, before the rows change around it. */
  const pinPlaces = () => rows.forEach((row) => sets.edit(row.id, { slot: row.place }));

  const removeRow = (id: string) => {
    notify('setRemoved');
    pinPlaces();
    setPicked(null);
    sets.drop(
      id,
      ids.filter((row) => row !== id),
    );
  };

  // The first row is the one being filled in; the rest can be moved among themselves.
  const first = correcting ? 0 : 1;
  const dragLeft = useDragOrder((from, to) => {
    pinPlaces();
    sets.arrange(moved(ids, from + first, to + first));
  });

  /** A deleted set is to do again, with what the advice says for it. */
  const deleteDone = async (set: LoggedSet) => {
    if (!(await actions.remove(set.id))) return;
    // The rest that this record started is no longer running.
    if (set.id === sorted.at(-1)?.id) actions.skipRest();
    // While the plan's order stands, the server brings the row back by itself.
    const counted = set.type === 'work' || set.type === 'failure';
    if (active && counted && sets.queue !== null) sets.arrange([...ids, crypto.randomUUID()]);
  };

  const cautionArea = (note: string): Area => {
    const prefix = note.split('_')[0];
    return (['elbow', 'wrist', 'knee', 'back'] as Area[]).find((a) => a === prefix) ?? 'shoulder';
  };
  // "No longer bothers": the limit ends, and the place leaves the list of watched ones.
  const forget = async (area: Area, limitId?: number) => {
    try {
      const limits = limitId === undefined ? await getLimits() : [];
      const ids =
        limitId === undefined ? limits.filter((l) => l.area === area).map((l) => l.id) : [limitId];
      await Promise.all(ids.map((id) => answerLimit(id, 'gone', today())));
      const coach = await getCoachSettings();
      if (coach.cautions.includes(area)) {
        await saveCoachSettings({ ...coach, cautions: coach.cautions.filter((a) => a !== area) });
      }
    } catch {
      // Nothing changed for the user; the note stays and can be tapped again.
    }
    actions.reload();
  };

  const removeExercise = async () => {
    // A skip asks for the reason, which can be left out; the working sets done already stay.
    // In a free workout an exercise with sets is taken away together with them.
    if (props.fromProgram || !done.length) return setSheet('drop');
    if (await confirm(t('workout.removeConfirm'))) actions.removeExercise();
  };

  const next = partner?.planned[0];
  const nextWeight = next?.weight ?? partner?.suggestion?.weight ?? null;

  return (
    <section className="exercise" aria-label={item.name}>
      <RecordCelebration sets={item.sets} name={item.name} />
      <header>
        {item.superset && (
          <span className="status superset">
            {t('superset.mark', { number: `${item.superset.position}` })}
          </span>
        )}
        <h2>{item.name}</h2>
        {item.replaced_name && <small>{t('workout.replaced', { name: item.replaced_name })}</small>}
      </header>
      <div className="exercise-links">
        <button type="button" className="secondary" onClick={actions.open}>
          {t('workout.about')}
        </button>
        <button type="button" className="secondary" onClick={actions.history}>
          {t('workout.history')}
        </button>
      </div>

      {item.hardship && (
        <p className="exercise-note">
          {t('hardship.mark', { reason: hardshipName(item.hardship).toLowerCase() })}
        </p>
      )}
      {active && item.pain && (
        <p className="exercise-note pain">
          {painText(item.pain.area, item.pain_today)}
          <button
            type="button"
            className="link quiet"
            onClick={() => void forget(item.pain!.area, item.pain!.id)}
          >
            {t('pain.gone')}
          </button>
        </p>
      )}
      {active && !item.pain && item.caution_note && (
        <p className="exercise-note">
          {t(`caution.${item.caution_note}`)}
          <button
            type="button"
            className="link quiet"
            onClick={() => void forget(cautionArea(item.caution_note!))}
          >
            {t('pain.gone')}
          </button>
        </p>
      )}
      {active && item.how_to.length > 0 && item.how_to_open && (
        <p className="hint">{t('workout.howToHint')}</p>
      )}
      {active && item.how_to.length > 0 && !item.how_to_open && (
        <details className="how-to">
          <summary>{t('workout.howTo')}</summary>
          <ul>
            {item.how_to.map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        </details>
      )}
      {item.note && <p className="pinned">{item.note}</p>}
      {active && advice && (
        <SuggestionBlock
          suggestion={advice}
          exerciseId={item.exercise_id}
          workoutId={active ? workoutId : undefined}
          history={item.recent}
          compact
          beginner={props.beginner}
          advised={item.adjustment != null}
          onClassic={actions.reload}
        />
      )}
      {active &&
        item.equipment === 'barbell' &&
        done.length === 0 &&
        advice?.reasons.some((r) => r.code === 'first_time_light') && (
          <button type="button" className="link" onClick={() => setSheet('dumbbells')}>
            {t('dumbbells.link')}
          </button>
        )}
      <ul className="list sets">
        {sorted.map((set, position) => (
          <DoneSet
            key={set.id}
            set={set}
            number={position + 1}
            item={item}
            actions={actions}
            drag={done.length > 1 ? dragDone(position) : undefined}
            open={editing === set.id}
            onOpen={() => setEditing(set.id)}
            onClose={() => setEditing(null)}
            onDelete={() => void deleteDone(set)}
          />
        ))}
        {waiting.map((entry, position) => (
          <li key={entry.key}>
            <button
              type="button"
              className="set-done pending"
              disabled={!entry.failed}
              onClick={() => void send(entry)}
            >
              <span className="set-type">
                {typeMark(entry.values.type, done.length + position + 1)}
              </span>
              <span>
                <SetText values={entry.values} />
              </span>
              {entry.failed && <span className="error">{t('workout.retry')}</span>}
            </button>
          </li>
        ))}
      </ul>
      {waiting.some((p) => p.failed) && <p className="error">{t('workout.notSent')}</p>}

      {active && item.adjustment && (
        <p className="adjust">
          {t(
            item.adjustment.code === 'offer_more' && item.adjustment.params.big
              ? 'reason.offer_more_big'
              : item.adjustment.code === 'offer_more' && item.adjustment.params.careful
                ? 'reason.offer_more_far'
                : item.adjustment.code === 'goal_kept' && item.adjustment.params.reserve
                  ? 'reason.goal_kept_reserve'
                  : item.adjustment.code === 'rest_more' && !item.adjustment.params.extra
                    ? 'reason.rest_more_choice'
                    : item.adjustment.code === 'too_heavy' && item.adjustment.params.back
                      ? 'reason.too_heavy_back'
                      : item.adjustment.code === 'too_heavy' && item.adjustment.params.last
                        ? 'reason.too_heavy_last'
                        : item.adjustment.code === 'too_heavy' && item.adjustment.params.record
                          ? 'reason.too_heavy_record'
                          : `reason.${item.adjustment.code}`,
            {
              ...Object.fromEntries(
                Object.entries(item.adjustment.params).map(([key, value]) => [
                  key,
                  paramText(key, value as string | number),
                ]),
              ),
              low: `${item.plan?.reps_low}`,
              // The notes about the targets come with their own ceiling.
              high: `${item.adjustment.params.high && item.suggestion?.targets ? item.adjustment.params.high : item.plan?.reps_high}`,
              step: weightText(item.step),
              keep: formatWeight(
                (item.adjustment.weight ?? 0) - Number(item.adjustment.params.step ?? 0),
              ),
              weight: item.adjustment.weight === null ? '' : formatWeight(item.adjustment.weight),
            },
          )}
          {props.nearEnd &&
            (item.adjustment.code === 'rest_more' || item.adjustment.code === 'enough_for_today') &&
            item.adjustment.params.lighter !== undefined &&
            ` ${t('workout.tiredEnd', { weight: formatWeight(Number(item.adjustment.params.lighter)) })}`}
        </p>
      )}
      {active &&
        item.adjustment?.code === 'rest_more' &&
        item.adjustment.params.extra &&
        rested !== item.sets.length && (
          <button
            type="button"
            className="secondary"
            onClick={() => {
              setRested(item.sets.length);
              actions.restMore();
            }}
          >
            {t('workout.restMore', { extra: item.adjustment.params.extra })}
          </button>
        )}
      {active && item.adjustment?.code === 'rest_more' && rested === item.sets.length && (
        <p className="hint" role="status">
          {t('workout.restAdded', { extra: item.adjustment.params.extra })}
        </p>
      )}

      {active && partner && next && (
        <p className="hint">
          {t('superset.next', {
            name: partner.name,
            weight: nextWeight === null ? '?' : formatWeight(nextWeight),
            reps: `${next.reps}`,
          })}
        </p>
      )}

      {active && shown.length > 0 && (
        <div className="offers" data-coach="offers">
          {shown.map((offer) => (
            <button
              key={offer.label}
              type="button"
              className={offer.role}
              aria-pressed={taken(offer)}
              onClick={() => take(offer.weight)}
            >
              {offer.label}
            </button>
          ))}
        </div>
      )}

      {current && !correcting && (
        <div className="entry" ref={entry}>
          {targets &&
            (current.fields.type === 'work' || current.fields.type === 'failure') &&
            workDone === targets.reps.length - 1 && (
              <p className="hint">
                {targets.open_last
                  ? t(item.needs_spotter ? 'even.lastSetSpotter' : 'even.lastSet', {
                      high: `${targets.ceiling}`,
                    })
                  : t('even.lastSetCareful')}
              </p>
            )}
          <SetEntry
            number={recorded + 1}
            fields={current.fields}
            item={item}
            onChange={(update) => change(current.id, update)}
            onDrop={
              rows.length > 1 || recorded > 0
                ? () =>
                    current.fields.type === 'warmup' ? setSheet('warmup') : removeRow(current.id)
                : undefined
            }
          />
          {(props.askReserve || item.probing) &&
            (current.fields.type === 'work' || current.fields.type === 'failure') && (
              <Reserve
                value={current.fields.type === 'failure' ? 0 : current.reserve}
                hint={props.reserveHint}
                onChange={(reserve) => change(current.id, { reserve })}
              />
            )}
          <button
            type="button"
            className="log"
            data-coach="check"
            aria-label={t('workout.done', { number: `${recorded + 1}` })}
            disabled={!toValues(current.fields)}
            onClick={() => void log(current)}
          >
            <Icon name="check" />
            {t('workout.log')}
          </button>
        </div>
      )}
      {left.length > 0 && (
        <section className="left">
          <strong>{t('workout.left', { count: `${left.length}` })}</strong>
          <ul className="left-list">
            {left.map((row, index) => {
              const weight = fieldKg(row.fields.weight);
              const open = picked === row.id;
              return (
                <li key={row.id} {...(left.length > 1 ? dragLeft(index) : {})}>
                  <button
                    type="button"
                    className="left-row"
                    aria-expanded={open}
                    onClick={() => setPicked(open ? null : row.id)}
                  >
                    <span className="set-type">
                      {typeMark(row.fields.type, recorded + first + index + 1)}
                    </span>
                    <span>
                      {weight === null ? '?' : formatWeight(weight)} × {row.fields.reps}
                      {row.openTo != null && row.openTo > Number(row.fields.reps) && '+'}
                    </span>
                  </button>
                  {open && (
                    <button
                      type="button"
                      className="icon drop"
                      aria-label={t('workout.dropRow')}
                      onClick={() => removeRow(row.id)}
                    >
                      <Icon name="close" />
                    </button>
                  )}
                </li>
              );
            })}
          </ul>
        </section>
      )}
      {active && !current && (
        <>
          {judged?.praise ? (
            <p className="beat praise">
              <Icon name="up" />
              <span>{judged.text}</span>
            </p>
          ) : (
            (!beat || toldMore) && <p className="hint">{finished}</p>
          )}
          {judged?.over && <p className="hint">{judged.over}</p>}
          {beat && (
            <p className="beat">
              <Icon name="check" />
              <span>{beatText(beat, toldMore)}</span>
            </p>
          )}
          {item.offer_last_set_rest && !offerHandled && (
            <section className="card" aria-label={t('workout.lastSetRest.title')}>
              <p>{t('workout.lastSetRest.ask')}</p>
              <div className="row">
                <button type="button" onClick={() => answerOffer(true)}>
                  {t('workout.lastSetRest.on')}
                </button>
                <button type="button" className="secondary" onClick={() => answerOffer(false)}>
                  {t('workout.lastSetRest.no')}
                </button>
              </div>
            </section>
          )}
          {props.onNext && (
            <button type="button" className="log" onClick={props.onNext}>
              {t('workout.next')}
              <Icon name="chevronRight" />
            </button>
          )}
        </>
      )}

      {active && (
        <div className="tools">
          <button type="button" className="secondary" onClick={addSet}>
            <Icon name="plus" />
            {t('workout.addSet')}
          </button>
          <button type="button" className="secondary" onClick={() => setSheet('pain')}>
            {t('workout.pain')}
          </button>
          <button
            type="button"
            className="secondary"
            data-coach="exercise-menu"
            aria-haspopup="dialog"
            onClick={() => setSheet('more')}
          >
            {t('workout.moreMenu')}
          </button>
        </div>
      )}
      {active && item.superset && (
        <>
          {item.superset.heavy_warning && <p className="hint">{t('superset.heavy')}</p>}
          <small>{t('superset.rest')}</small>
          <Chips
            name={t('superset.rest')}
            values={PAIR_RESTS}
            selected={props.pairRest}
            label={formatClock}
            onSelect={props.onPairRest}
          />
        </>
      )}
      {sheet === 'more' && (
        <Sheet title={t('workout.menu')} onClose={() => setSheet(null)}>
          <button
            type="button"
            className="choice"
            onClick={() => {
              setWhy(null);
              setSheet('replace');
            }}
          >
            <strong>{t('workout.replace')}</strong>
          </button>
          {(item.superset || props.hasNext) && (
            <button
              type="button"
              className="choice"
              onClick={() => {
                setSheet(null);
                actions.superset(!item.superset);
              }}
            >
              <strong>{t(item.superset ? 'superset.split' : 'superset.pair')}</strong>
            </button>
          )}
          <button type="button" className="choice" onClick={() => setSheet('step')}>
            <strong>{t('workout.step', { step: formatNumber(item.step) })}</strong>
          </button>
          <hr />
          <button
            type="button"
            className="choice danger"
            onClick={() => {
              setSheet(null);
              void removeExercise();
            }}
          >
            <strong>
              {t(props.fromProgram ? 'workout.skipExercise' : 'workout.removeExercise')}
            </strong>
          </button>
        </Sheet>
      )}
      {sheet === 'dumbbells' && (
        <DumbbellSheet
          workoutId={workoutId}
          itemId={item.id}
          actions={actions}
          onClose={() => setSheet(null)}
        />
      )}
      {sheet === 'replace' && (
        <ReplacePanel
          workoutId={workoutId}
          itemId={item.id}
          actions={actions}
          initial={why}
          onPain={() => setSheet('pain')}
          onClose={() => setSheet(null)}
        />
      )}
      {sheet === 'pain' && (
        <PainSheet
          onArea={actions.reportPain}
          choices={{
            replace: () => {
              setWhy('discomfort');
              setSheet('replace');
            },
            stop: () => actions.stop('discomfort'),
            easier:
              item.lighter_weight === null
                ? undefined
                : () => {
                    setEased(item.lighter_weight);
                    sets.forgetValues();
                  },
          }}
          onClose={() => setSheet((now) => (now === 'pain' ? null : now))}
        />
      )}
      {sheet === 'drop' && (
        <HardshipSheet
          mode="remove"
          fromProgram={props.fromProgram}
          tiredWeight={item.tired_weight}
          sickWeight={item.lighter_weight}
          plannedSets={item.plan?.sets ?? 0}
          onEase={(reason, weight, newSets) => {
            if (weight !== null) {
              setEased(weight);
              sets.forgetValues();
            }
            actions.ease(reason, newSets ?? undefined);
          }}
          onPain={() => setSheet('pain')}
          onRemove={(reason) => {
            // Recorded sets stay: the exercise is only closed for today.
            if (done.length) actions.stop(reason ?? undefined);
            else actions.removeExercise(reason ?? undefined);
          }}
          onClose={() => setSheet((now) => (now === 'drop' ? null : now))}
        />
      )}
      {sheet === 'warmup' && current && (
        <Sheet title={t('warmup.title')} onClose={() => setSheet(null)}>
          <p className="hint">{t('warmup.ask')}</p>
          <button
            type="button"
            className="choice"
            onClick={() => {
              setSheet(null);
              removeRow(current.id);
            }}
          >
            <strong>{t('warmup.today')}</strong>
          </button>
          {item.plan?.warmup !== 'one' && (
            <button
              type="button"
              className="choice"
              onClick={() => {
                setSheet(null);
                actions.warmup('one');
              }}
            >
              <strong>{t('warmup.one')}</strong>
              <small>{t('warmup.oneHint')}</small>
            </button>
          )}
          <button
            type="button"
            className="choice danger"
            onClick={() => {
              setSheet(null);
              actions.warmup('none');
            }}
          >
            <strong>{t('warmup.none')}</strong>
            <small>{props.fromProgram ? t('warmup.noneProgram') : t('warmup.noneHint')}</small>
          </button>
          <button type="button" className="secondary" onClick={() => setSheet(null)}>
            {t('warmup.keep')}
          </button>
        </Sheet>
      )}
      {sheet === 'step' && (
        <StepSheet item={item} onSaved={actions.reload} onClose={() => setSheet(null)} />
      )}
    </section>
  );
}
