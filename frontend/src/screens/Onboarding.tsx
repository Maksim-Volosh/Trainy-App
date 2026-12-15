import { useCallback, useEffect, useState } from 'react';

import {
  createFromTemplate,
  getCoachSettings,
  getProfile,
  getTemplatePreview,
  listPrograms,
  saveCoachSettings,
  saveProfile,
  type Area,
  type MuscleGroup,
  type CoachSettings,
  type Profile,
  type ProfileData,
  type TemplatePreview,
} from '../api/client';
import { Chips, LoadError, Skeleton } from '../components';
import { useBackButton } from '../useBackButton';
import { t, type TranslationKey } from '../i18n';
import { useLoad } from '../useLoad';
import { Catalog } from './Catalog';
import { ExerciseCard } from './ExerciseCard';
import { HistoryRead } from './HistoryRead';
import { ImportScreen } from './ImportScreen';
import { AccentChips } from './Accents';
import { Adjustments } from './Adjustments';
import { CautionChips } from './Pain';
import { ProfileForm, type ProfileField } from './ProfileForm';
import { Tour, Welcome } from './Prologue';
import { TrainerReply, TrainerSays } from './Trainer';

// One question a screen; under the answers it says what they change.
const QUESTIONS: { title: TranslationKey; field: ProfileField }[] = [
  { title: 'onboarding.qExperience', field: 'experience' },
  { title: 'onboarding.qGoal', field: 'goal' },
  { title: 'onboarding.qDays', field: 'days_per_week' },
  { title: 'onboarding.qMinutes', field: 'minutes' },
];
const CAUTIONS = QUESTIONS.length + 1;
const BAR = CAUTIONS + 1;
const ACCENTS = BAR + 1;
const PROGRAM = ACCENTS + 1;
// The empty bar of a gym: the first weight of a barbell exercise is never below it.
const BARS = [20, 15, 10];
const END = PROGRAM + 1;

function effect(field: ProfileField, answers: ProfileData): TranslationKey {
  if (field === 'experience') {
    return answers.experience ? `onboarding.eExp_${answers.experience}` : 'onboarding.eExperience';
  }
  if (field === 'goal') {
    return answers.goal ? `onboarding.eGoal_${answers.goal}` : 'onboarding.eGoal';
  }
  return field === 'days_per_week' ? 'onboarding.eDays' : 'onboarding.eMinutes';
}

/** Whether the light start and the search for the working weight are on. */
function helps(answers: ProfileData, coach: CoachSettings | null): boolean {
  const byExperience = answers.experience === 'beginner' || answers.experience === 'up_to_year';
  return coach?.first_weight_help ?? byExperience;
}

// Where the user stopped: closing the app in the middle of the first minutes brings them back here.
const SAVED_KEY = 'trainy.onboarding';

interface Saved {
  intro: 'welcome' | 'tour' | null;
  step: number;
  answers: Partial<ProfileData>;
  cautions: Area[] | null;
  excluded?: Area[];
  accents?: MuscleGroup[];
  bar: number;
  sub: { noApps: boolean; fromHistory: boolean };
}

function readSaved(): Saved | null {
  try {
    return JSON.parse(localStorage.getItem(SAVED_KEY) ?? 'null') as Saved | null;
  } catch {
    return null;
  }
}

interface Props {
  profile: Profile;
  onDone: (createProgram: boolean) => void;
}

export function Onboarding({ profile, onDone }: Props) {
  // The first minute: who we are, then the scenes; after them the questions begin.
  const [saved] = useState(readSaved);
  const [intro, setIntro] = useState<'welcome' | 'tour' | null>(saved ? saved.intro : 'welcome');
  const [step, setStep] = useState(saved?.step ?? 1);
  // The questions start clean, whatever was answered before a reset.
  const [answers, setAnswers] = useState<ProfileData>({
    ...profile,
    experience: null,
    goal: null,
    days_per_week: null,
    minutes: null,
    ...saved?.answers,
  });
  const [cautions, setCautions] = useState<Area[] | null>(saved?.cautions ?? null);
  const [excluded, setExcluded] = useState<Area[]>(saved?.excluded ?? []);
  const [bar, setBar] = useState(saved?.bar ?? 20);
  const [accents, setAccents] = useState<MuscleGroup[]>(saved?.accents ?? []);
  const [sub, setSub] = useState(saved?.sub ?? { noApps: false, fromHistory: false });
  // The step stays built under the card, so the open program and the scroll are still there.
  const [cardId, setCardId] = useState<number | null>(null);
  const [coach, setCoach] = useState<CoachSettings | null>(null);
  // How step six ended: the first day of the taken program, if one was taken.
  const [firstDay, setFirstDay] = useState<string | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    localStorage.setItem(
      SAVED_KEY,
      JSON.stringify({
        intro,
        step,
        answers,
        cautions,
        excluded,
        accents,
        bar,
        sub,
      } satisfies Saved),
    );
  }, [intro, step, answers, cautions, excluded, accents, bar, sub]);

  // Telegram's back button goes one stage back: the card, a program step, a question, the scenes.
  // On the program step the step itself decides (it has stages of its own).
  const back =
    cardId !== null
      ? () => setCardId(null)
      : intro === 'welcome'
        ? null
        : intro === 'tour'
          ? () => setIntro('welcome')
          : step === 1
            ? () => setIntro('tour')
            : step < PROGRAM
              ? () => setStep(step - 1)
              : null;
  useBackButton(back);

  useEffect(() => {
    getCoachSettings().then(setCoach, () => setCoach(null));
  }, []);

  const next = () => setStep(step + 1);
  const finish = async (open: boolean) => {
    try {
      await saveProfile({ ...answers, onboarded: true });
      // Everything here is new to this user: no card about what has changed.
      const current = await getCoachSettings();
      await saveCoachSettings({ ...current, seen_whats_new: true });
      localStorage.removeItem(SAVED_KEY);
      onDone(open);
    } catch {
      setFailed(true);
    }
  };
  const question = QUESTIONS[step - 1];

  if (intro === 'welcome') return <Welcome onStart={() => setIntro('tour')} />;
  if (intro === 'tour') return <Tour onDone={() => setIntro(null)} />;

  return (
    <main className="screen onboarding" key={step}>
      {step < END && (
        <div className="step">
          <p className="hint">{t('onboarding.step', { number: `${step}`, count: `${PROGRAM}` })}</p>
        </div>
      )}
      {question && (
        <>
          <TrainerSays>
            <h1>{t(question.title)}</h1>
          </TrainerSays>
          <div className="answers">
            <ProfileForm
              profile={answers}
              fields={[question.field]}
              bare
              onChange={(change) => setAnswers((current) => ({ ...current, ...change }))}
            />
          </div>
          <TrainerReply key={effect(question.field, answers)}>
            {t(effect(question.field, answers))}
          </TrainerReply>
          <button
            type="button"
            className="pin"
            disabled={answers[question.field] == null}
            onClick={next}
          >
            {t('onboarding.next')}
          </button>
          {step > 1 && (
            <button type="button" className="secondary" onClick={() => setStep(step - 1)}>
              {t('onboarding.prev')}
            </button>
          )}
        </>
      )}
      {step === CAUTIONS && (
        <>
          <TrainerSays>
            <h1>{t('onboarding.qCautions')}</h1>
          </TrainerSays>
          <CautionChips
            cautions={cautions ?? []}
            excluded={excluded}
            onChange={(care) => {
              setCautions(care.cautions);
              setExcluded(care.excluded);
            }}
          />
          <button
            type="button"
            className="chip"
            aria-pressed={cautions?.length === 0}
            onClick={() => {
              setCautions([]);
              setExcluded([]);
            }}
          >
            {t('news.nothing')}
          </button>
          <TrainerReply>{t('onboarding.eCautions')}</TrainerReply>
          <button type="button" className="pin" disabled={cautions === null} onClick={next}>
            {t('onboarding.next')}
          </button>
          {step > 1 && (
            <button type="button" className="secondary" onClick={() => setStep(step - 1)}>
              {t('onboarding.prev')}
            </button>
          )}
        </>
      )}
      {step === BAR && (
        <>
          <TrainerSays>
            <h1>{t('onboarding.qBar')}</h1>
          </TrainerSays>
          <Chips
            name={t('onboarding.qBar')}
            values={BARS}
            selected={bar}
            label={(value) => t('onboarding.barKg', { weight: `${value}` })}
            onSelect={setBar}
          />
          <TrainerReply>{t('onboarding.eBar')}</TrainerReply>
          <button type="button" className="pin" onClick={next}>
            {t('onboarding.next')}
          </button>
          <button type="button" className="secondary" onClick={() => setStep(step - 1)}>
            {t('onboarding.prev')}
          </button>
        </>
      )}
      {step === ACCENTS && (
        <>
          <TrainerSays>
            <h1>{t('onboarding.qAccents')}</h1>
          </TrainerSays>
          <AccentChips value={accents} onChange={setAccents} />
          <TrainerReply>{t('onboarding.eAccents')}</TrainerReply>
          <button type="button" className="pin" onClick={next}>
            {t('onboarding.next')}
          </button>
          <button type="button" className="secondary" onClick={() => setStep(step - 1)}>
            {t('onboarding.prev')}
          </button>
        </>
      )}
      {step === PROGRAM && (
        <ProgramStep
          bar={bar}
          accents={accents}
          sub={sub}
          onSub={setSub}
          cardOpen={cardId !== null}
          onCard={setCardId}
          answers={answers}
          cautions={cautions}
          excluded={excluded}
          onTaken={(day) => {
            setFirstDay(day);
            next();
          }}
          onNone={next}
          onDays={(count) => setAnswers((current) => ({ ...current, days_per_week: count }))}
          onExperience={(value) => setAnswers((current) => ({ ...current, experience: value }))}
          onBack={() => setStep(step - 1)}
        />
      )}
      {step === END && (
        <>
          <TrainerSays>
            <h1>{t('onboarding.ready')}</h1>
          </TrainerSays>
          {firstDay ? (
            <p>
              {t(helps(answers, coach) ? 'onboarding.firstLight' : 'onboarding.first', {
                day: firstDay,
              })}
            </p>
          ) : (
            <Readiness />
          )}
          {firstDay && accents.length > 0 && <p className="hint">{t('onboarding.accentsNext')}</p>}
          <button type="button" className="pin" onClick={() => void finish(false)}>
            {t('onboarding.finish')}
          </button>
        </>
      )}
      {failed && <p className="error">{t('notSaved')}</p>}
      {cardId !== null && (
        <div className="screen card-overlay">
          <ExerciseCard
            id={cardId}
            version={0}
            preview
            onDeleted={() => setCardId(null)}
            onSaved={() => setCardId(null)}
          />
          {!window.Telegram?.WebApp.BackButton && (
            <button type="button" className="link" onClick={() => setCardId(null)}>
              {t('onboarding.back')}
            </button>
          )}
        </div>
      )}
    </main>
  );
}

interface Loaded {
  existing: string | null;
  preview: TemplatePreview | null;
}

function ProgramStep(props: {
  answers: ProfileData;
  cautions: Area[] | null;
  excluded: Area[];
  accents: MuscleGroup[];
  bar: number;
  /** Which question of the step was reached: kept for the user who closes the app. */
  sub: { noApps: boolean; fromHistory: boolean };
  onSub: (sub: { noApps: boolean; fromHistory: boolean }) => void;
  cardOpen: boolean;
  /** An exercise of a program was tapped: its card opens over the step. */
  onCard: (id: number) => void;
  onTaken: (firstDay: string) => void;
  onNone: () => void;
  /** The user corrected how many times a week they train after reading their history. */
  onDays: (days: number) => void;
  onExperience: (experience: NonNullable<ProfileData['experience']>) => void;
  onBack: () => void;
}) {
  const { answers, cautions, excluded, accents, bar } = props;
  const [all, setAll] = useState(false);
  const [others, setOthers] = useState(false);
  const [importing, setImporting] = useState(false);
  const [imported, setImported] = useState(false);
  // Someone who trained before is asked about other apps once; the history changes the offer.
  const { noApps, fromHistory } = props.sub;
  const setNoApps = (value: boolean) => props.onSub({ ...props.sub, noApps: value });
  const setFromHistory = (value: boolean) => props.onSub({ ...props.sub, fromHistory: value });
  const [status, setStatus] = useState<'idle' | 'taking' | 'failed'>('idle');

  // The program is built on the server from the saved answers.
  const { data, error, reload } = useLoad(
    useCallback(async (): Promise<Loaded> => {
      await saveProfile({ ...answers, onboarded: false });
      const coach = await getCoachSettings();
      await saveCoachSettings({
        ...coach,
        bar_weight: bar,
        accents,
        ...(cautions ? { cautions, excluded } : {}),
      });
      const existing = (await listPrograms()).find((program) => program.is_active);
      if (existing) return { existing: existing.name, preview: null };
      return { existing: null, preview: await getTemplatePreview() };
    }, [answers, cautions, excluded, accents, bar]),
  );

  const goBack = props.cardOpen
    ? null
    : importing
      ? () => {
          setImporting(false);
          setImported(false);
        }
      : fromHistory
        ? () => setFromHistory(false)
        : noApps
          ? () => setNoApps(false)
          : props.onBack;
  useBackButton(goBack);

  if (importing) {
    // After the file is taken in, the trainer reads it aloud; the program is then built again.
    if (imported) {
      return (
        <HistoryRead
          days={answers.days_per_week ?? null}
          experience={answers.experience}
          onDays={props.onDays}
          onExperience={props.onExperience}
          onDone={() => {
            setImporting(false);
            setImported(false);
            setFromHistory(true);
            reload();
          }}
        />
      );
    }
    return (
      <>
        <ImportScreen onImported={() => setImported(true)} />
        <button type="button" className="pin" onClick={() => setImporting(false)}>
          {t('onboarding.back')}
        </button>
      </>
    );
  }
  if (error !== undefined) {
    return (
      <>
        <LoadError onRetry={reload} />
        <button type="button" className="link" onClick={props.onNone}>
          {t('onboarding.noProgram')}
        </button>
      </>
    );
  }
  if (!data) return <Skeleton />;
  const { preview } = data;
  if (!preview) {
    return (
      <>
        <h1>{t('onboarding.program')}</h1>
        <p>{t('onboarding.hasProgram', { name: data.existing ?? '' })}</p>
        <button type="button" className="pin" onClick={props.onNone}>
          {t('onboarding.next')}
        </button>
      </>
    );
  }

  const beginner = answers.experience === 'beginner';
  if (!beginner && !noApps && !fromHistory) {
    return (
      <>
        <TrainerSays>
          <h1>{t('onboarding.qApps')}</h1>
        </TrainerSays>
        <TrainerReply>{t('onboarding.eApps')}</TrainerReply>
        <button type="button" className="pin" onClick={() => setImporting(true)}>
          {t('onboarding.appsYes')}
        </button>
        <button type="button" className="secondary" onClick={() => setNoApps(true)}>
          {t('onboarding.appsNo')}
        </button>
        <button type="button" className="link" onClick={props.onBack}>
          {t('onboarding.prev')}
        </button>
      </>
    );
  }
  if (fromHistory) {
    return (
      <>
        <Catalog
          featured
          days={answers.days_per_week ?? undefined}
          title={t('onboarding.fromHistory')}
          sub={t('onboarding.fromHistorySub')}
          onTaken={(program) => props.onTaken(program.days[0]?.name ?? '')}
          onOpenExercise={props.onCard}
        />
        <button type="button" className="secondary" onClick={props.onNone}>
          {t('onboarding.noProgram')}
        </button>
      </>
    );
  }

  const { days } = preview;
  const average = (values: number[]) =>
    Math.round(values.reduce((sum, value) => sum + value, 0) / values.length);
  const take = () => {
    setStatus('taking');
    createFromTemplate().then(
      () => props.onTaken(days[0].name),
      () => setStatus('failed'),
    );
  };

  return (
    <>
      <TrainerSays>
        <h1>{t('onboarding.program')}</h1>
      </TrainerSays>
      <section className="card assembled">
        <h2>{preview.name}</h2>
        <p className="hint">
          {t('onboarding.summary', {
            days: `${days.length}`,
            exercises: `${average(days.map((day) => day.exercises.length))}`,
            minutes: `${average(days.map((day) => day.minutes))}`,
          })}
        </p>
        <Adjustments adjustments={preview.adjustments} />
        {(all ? days : days.slice(0, 1)).map((day) => (
          <div key={day.name}>
            <strong>{day.name}</strong>
            <ol className="build">
              {day.exercises.map((item, index) => (
                <li
                  key={`${item.name}-${index}`}
                  style={{ animationDelay: `${900 + index * 160}ms` }}
                >
                  <button type="button" onClick={() => props.onCard(item.exercise_id)}>
                    <span>{String(index + 1).padStart(2, '0')}</span>
                    {item.name}
                  </button>
                </li>
              ))}
            </ol>
          </div>
        ))}
        {!all && days.length > 1 && (
          <button type="button" className="link" onClick={() => setAll(true)}>
            {t('onboarding.allDays')}
          </button>
        )}
      </section>
      <p className="hint">{t('onboarding.rotation')}</p>
      <p className="hint">{t('onboarding.scheme')}</p>
      <button type="button" className="pin" disabled={status === 'taking'} onClick={take}>
        {t('onboarding.take')}
      </button>
      <button type="button" className="secondary" onClick={() => setOthers((shown) => !shown)}>
        {t('onboarding.otherPrograms')}
      </button>
      <button type="button" className="secondary" onClick={props.onNone}>
        {t('onboarding.noProgram')}
      </button>
      {others && (
        <Catalog
          days={answers.days_per_week ?? undefined}
          onTaken={(program) => props.onTaken(program.days[0]?.name ?? '')}
          onOpenExercise={props.onCard}
        />
      )}
      {beginner && (
        <button type="button" className="link" onClick={() => setImporting(true)}>
          {t('onboarding.history')}
        </button>
      )}
      <button type="button" className="link" onClick={props.onBack}>
        {t('onboarding.prev')}
      </button>
      {status === 'failed' && <p className="error">{t('notSaved')}</p>}
    </>
  );
}

/** Asked at the end, after a possible import. */
function Readiness() {
  const { data } = useLoad(useCallback(() => getProfile(), []));
  if (!data) return null;
  const count = data.exercises_with_history;
  return (
    <p>
      {count ? t('onboarding.readyHistory', { count: `${count}` }) : t('onboarding.readyEmpty')}
    </p>
  );
}
