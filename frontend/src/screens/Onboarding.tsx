import { useCallback, useState } from 'react';

import { getProfile, saveProfile, type Profile, type ProfileData } from '../api/client';
import { t, type TranslationKey } from '../i18n';
import { useLoad } from '../useLoad';
import { ImportScreen } from './ImportScreen';
import { ProfileForm, type ProfileField } from './ProfileForm';

const QUESTIONS: { title: TranslationKey; fields: ProfileField[] }[] = [
  { title: 'onboarding.qExperience', fields: ['experience'] },
  { title: 'onboarding.qGoal', fields: ['goal'] },
  { title: 'onboarding.mode', fields: ['days_per_week', 'minutes'] },
  { title: 'onboarding.about', fields: ['sex', 'birth_year', 'height_cm', 'body_weight'] },
];
// Welcome, the questions, history, program, the end.
const HISTORY = QUESTIONS.length + 1;
const PROGRAM = HISTORY + 1;
const END = PROGRAM + 1;

interface Props {
  profile: Profile;
  onDone: (createProgram: boolean) => void;
}

export function Onboarding({ profile, onDone }: Props) {
  const [step, setStep] = useState(0);
  const [answers, setAnswers] = useState<ProfileData>(profile);
  const [createProgram, setCreateProgram] = useState(false);
  const [failed, setFailed] = useState(false);

  const finish = (open: boolean) =>
    saveProfile({ ...answers, onboarded: true }).then(
      () => onDone(open),
      () => setFailed(true),
    );
  const next = () => setStep(step + 1);
  const question = QUESTIONS[step - 1];

  return (
    <main className="screen onboarding" key={step}>
      {step > 0 && (
        <p className="hint">{t('onboarding.step', { number: `${step}`, count: `${END}` })}</p>
      )}
      {step === 0 && (
        <>
          <h1>Trainy</h1>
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
          <p className="hint">{t('profile.noEffect')}</p>
          <ProfileForm
            profile={answers}
            fields={question.fields}
            bare={question.fields.length === 1}
            onChange={(change) => setAnswers((current) => ({ ...current, ...change }))}
          />
          <button type="button" onClick={next}>
            {t('onboarding.next')}
          </button>
          <button type="button" className="link" onClick={next}>
            {t('onboarding.skip')}
          </button>
        </>
      )}
      {step === HISTORY && (
        <>
          <p className="hint">{t('onboarding.history')}</p>
          <ImportScreen onImported={() => undefined} />
          <button type="button" onClick={next}>
            {t('onboarding.next')}
          </button>
          <button type="button" className="link" onClick={next}>
            {t('onboarding.noHistory')}
          </button>
        </>
      )}
      {step === PROGRAM && (
        <>
          <h1>{t('onboarding.program')}</h1>
          <p className="hint">{t('onboarding.programHint')}</p>
          <button
            type="button"
            onClick={() => {
              setCreateProgram(true);
              next();
            }}
          >
            {t('onboarding.createProgram')}
          </button>
          <button type="button" className="secondary" onClick={next}>
            {t('onboarding.noProgram')}
          </button>
        </>
      )}
      {step === END && (
        <>
          <h1>{t('onboarding.ready')}</h1>
          <Readiness />
          <button type="button" onClick={() => void finish(createProgram)}>
            {t('onboarding.finish')}
          </button>
        </>
      )}
      {failed && <p className="error">{t('notSaved')}</p>}
    </main>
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
