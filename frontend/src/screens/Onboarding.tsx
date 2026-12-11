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
  type CoachSettings,
  type Profile,
  type ProfileData,
  type TemplatePreview,
} from '../api/client';
import { LoadError, Skeleton } from '../components';
import { t, type TranslationKey } from '../i18n';
import { useLoad } from '../useLoad';
import { ImportScreen } from './ImportScreen';
import { CautionChips } from './Pain';
import { ProfileForm, type ProfileField } from './ProfileForm';

// One question a screen; under the answers it says what they change.
const QUESTIONS: { title: TranslationKey; field: ProfileField }[] = [
  { title: 'onboarding.qExperience', field: 'experience' },
  { title: 'onboarding.qGoal', field: 'goal' },
  { title: 'onboarding.qDays', field: 'days_per_week' },
  { title: 'onboarding.qMinutes', field: 'minutes' },
];
const CAUTIONS = QUESTIONS.length + 1;
const PROGRAM = CAUTIONS + 1;
const END = PROGRAM + 1;

function effect(field: ProfileField, answers: ProfileData): TranslationKey {
  if (field === 'experience') {
    if (!answers.experience) return 'onboarding.eExperience';
    return answers.experience === 'beginner' ? 'onboarding.eBeginner' : 'onboarding.eExperienced';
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

interface Props {
  profile: Profile;
  onDone: (createProgram: boolean) => void;
}

export function Onboarding({ profile, onDone }: Props) {
  const [step, setStep] = useState(0);
  const [answers, setAnswers] = useState<ProfileData>(profile);
  const [cautions, setCautions] = useState<Area[] | null>(null);
  const [coach, setCoach] = useState<CoachSettings | null>(null);
  // How step six ended: the first day of the taken program, or an own one to make.
  const [firstDay, setFirstDay] = useState<string | null>(null);
  const [own, setOwn] = useState(false);
  const [failed, setFailed] = useState(false);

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
      onDone(open);
    } catch {
      setFailed(true);
    }
  };
  const question = QUESTIONS[step - 1];

  return (
    <main className="screen onboarding" key={step}>
      {step > 0 && step < END && (
        <div className="step">
          <p className="hint">{t('onboarding.step', { number: `${step}`, count: `${PROGRAM}` })}</p>
          {step < PROGRAM && (
            <button type="button" className="link" onClick={next}>
              {t('onboarding.skip')}
            </button>
          )}
        </div>
      )}
      {step === 0 && (
        <>
          <h1>{t('onboarding.title')}</h1>
          <p>{t('onboarding.welcome')}</p>
          <button type="button" onClick={next}>
            {t('onboarding.start')}
          </button>
          <button type="button" className="link" onClick={() => void finish(false)}>
            {t('onboarding.skipAll')}
          </button>
        </>
      )}
      {question && (
        <>
          <h1>{t(question.title)}</h1>
          <ProfileForm
            profile={answers}
            fields={[question.field]}
            bare
            onChange={(change) => setAnswers((current) => ({ ...current, ...change }))}
          />
          <p className="hint">{t(effect(question.field, answers))}</p>
          <button type="button" onClick={next}>
            {t('onboarding.next')}
          </button>
        </>
      )}
      {step === CAUTIONS && (
        <>
          <h1>{t('onboarding.qCautions')}</h1>
          <CautionChips selected={cautions ?? []} onChange={setCautions} />
          <button
            type="button"
            className="chip"
            aria-pressed={cautions?.length === 0}
            onClick={() => setCautions([])}
          >
            {t('news.nothing')}
          </button>
          <p className="hint">{t('onboarding.eCautions')}</p>
          <button type="button" onClick={next}>
            {t('onboarding.next')}
          </button>
        </>
      )}
      {step === PROGRAM && (
        <ProgramStep
          answers={answers}
          cautions={cautions}
          onTaken={(day) => {
            setFirstDay(day);
            next();
          }}
          onOwn={() => {
            setOwn(true);
            next();
          }}
          onNone={next}
        />
      )}
      {step === END && (
        <>
          <h1>{t('onboarding.ready')}</h1>
          {firstDay ? (
            <p>
              {t(helps(answers, coach) ? 'onboarding.firstLight' : 'onboarding.first', {
                day: firstDay,
              })}
            </p>
          ) : (
            <Readiness />
          )}
          <button type="button" onClick={() => void finish(own)}>
            {t('onboarding.finish')}
          </button>
        </>
      )}
      {failed && <p className="error">{t('notSaved')}</p>}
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
  onTaken: (firstDay: string) => void;
  onOwn: () => void;
  onNone: () => void;
}) {
  const { answers, cautions } = props;
  const [all, setAll] = useState(false);
  const [importing, setImporting] = useState(false);
  const [status, setStatus] = useState<'idle' | 'taking' | 'failed'>('idle');

  // The program is built on the server from the saved answers.
  const { data, error, reload } = useLoad(
    useCallback(async (): Promise<Loaded> => {
      await saveProfile({ ...answers, onboarded: false });
      if (cautions) {
        await saveCoachSettings({ ...(await getCoachSettings()), cautions });
      }
      const existing = (await listPrograms()).find((program) => program.is_active);
      if (existing) return { existing: existing.name, preview: null };
      return { existing: null, preview: await getTemplatePreview() };
    }, [answers, cautions]),
  );

  if (importing) {
    return (
      <>
        <ImportScreen onImported={() => undefined} />
        <button type="button" onClick={() => setImporting(false)}>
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
        <button type="button" onClick={props.onNone}>
          {t('onboarding.next')}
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
      <h1>{t('onboarding.program')}</h1>
      <section className="card">
        <h2>{preview.name}</h2>
        <p className="hint">
          {t('onboarding.summary', {
            days: `${days.length}`,
            exercises: `${average(days.map((day) => day.exercises.length))}`,
            minutes: `${average(days.map((day) => day.minutes))}`,
          })}
        </p>
        {(all ? days : days.slice(0, 1)).map((day) => (
          <p key={day.name}>
            <strong>{day.name}.</strong> {day.exercises.map((item) => item.name).join(', ')}
          </p>
        ))}
        {!all && days.length > 1 && (
          <button type="button" className="link" onClick={() => setAll(true)}>
            {t('onboarding.allDays')}
          </button>
        )}
      </section>
      <p className="hint">{t('onboarding.rotation')}</p>
      <button type="button" disabled={status === 'taking'} onClick={take}>
        {t('onboarding.take')}
      </button>
      <button type="button" className="secondary" onClick={props.onOwn}>
        {t('onboarding.createProgram')}
      </button>
      <button type="button" className="secondary" onClick={props.onNone}>
        {t('onboarding.noProgram')}
      </button>
      <button type="button" className="link" onClick={() => setImporting(true)}>
        {t('onboarding.history')}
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
