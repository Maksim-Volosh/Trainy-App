import { useCallback, useState } from 'react';

import {
  exportData,
  getCoachSettings,
  getProfile,
  getSettings,
  saveCoachSettings,
  saveProfile,
  saveSettings,
  type CoachSettings,
  type Muscle,
  type Profile,
  type ReserveMode,
  type Settings,
  type SettingsData,
} from '../api/client';
import { ACCENTS, applyAccent } from '../accent';
import { LoadError, Skeleton } from '../components';
import { formatNumber, parseNumber } from '../format';
import { options, t, type TranslationKey } from '../i18n';
import { useLoad } from '../useLoad';
import { ProfileForm, type ProfileField } from './ProfileForm';
import { CautionChips } from './Pain';

export const APP_VERSION = '1.0';

const FIELDS: ProfileField[] = ['experience', 'goal', 'days_per_week', 'minutes'];
// Nothing uses these yet.
const ABOUT_ME: ProfileField[] = ['sex', 'birth_year', 'height_cm', 'body_weight'];
const SWITCHES = [
  ['breaks', 'profile.breaks', 'profile.breaksHint', 'profile.breaksMore'],
  ['adjust', 'profile.adjust', 'profile.adjustHint', 'profile.adjustMore'],
  ['plateau', 'profile.plateau', 'profile.plateauHint', 'profile.plateauMore'],
  ['muscle_counter', 'profile.counter', 'profile.counterHint', 'profile.counterMore'],
] as const;
const RESTS = [
  ['rest_compound_seconds', 'default_rest_compound', 'profile.restCompound'],
  ['rest_isolation_seconds', 'default_rest_isolation', 'profile.restIsolation'],
  ['rest_warmup_seconds', 'default_rest_warmup', 'profile.restWarmup'],
] as const;

function Check(props: {
  label: TranslationKey;
  hint?: TranslationKey;
  checked: boolean;
  onChange: (checked: boolean) => void;
}) {
  return (
    <label className="check">
      <input
        type="checkbox"
        checked={props.checked}
        onChange={(event) => props.onChange(event.target.checked)}
      />
      <span>
        {t(props.label)}
        {props.hint && <small>{t(props.hint)}</small>}
      </span>
    </label>
  );
}

const PLATE_SIZES = [1.25, 2.5, 5];

const RESERVE_MODES = [
  ['auto', 'profile.reserveAuto'],
  ['always', 'profile.reserveAlways'],
  ['never', 'profile.reserveNever'],
] as const;

function Training(props: {
  initial: CoachSettings;
  reserve: boolean;
  experience: Profile['experience'];
  onReserve: (on: boolean) => void;
}) {
  const [coach, setCoach] = useState(props.initial);
  const [failed, setFailed] = useState(false);
  const change = (part: Partial<CoachSettings>) => {
    const next = { ...coach, ...part };
    setCoach(next);
    saveCoachSettings(next).then(
      () => setFailed(false),
      () => setFailed(true),
    );
  };
  // The older switch, known to the previous version too: off means the mode "never".
  const mode = coach.reserve_mode === 'auto' && !props.reserve ? 'never' : coach.reserve_mode;

  return (
    <>
      <section className="card">
        <h2>{t('profile.training')}</h2>
        {failed && <p className="error">{t('notSaved')}</p>}
        <label>
          {t('profile.reserve')}
          <select
            value={mode}
            onChange={(event) => {
              const next = event.target.value as ReserveMode;
              change({ reserve_mode: next });
              props.onReserve(next !== 'never');
            }}
          >
            {RESERVE_MODES.map(([value, label]) => (
              <option key={value} value={value}>
                {t(label)}
              </option>
            ))}
          </select>
        </label>
        <p className="hint">{t('profile.reserveHint')}</p>
        <label>
          {t('profile.bar')}
          <input
            inputMode="decimal"
            defaultValue={formatNumber(coach.bar_weight)}
            onBlur={(event) => {
              const bar = parseNumber(event.target.value);
              if (bar !== null && bar >= 0 && bar <= 50) change({ bar_weight: bar });
            }}
          />
        </label>
        <label>
          {t('profile.smallestPlate')}
          <select
            value={coach.smallest_plate}
            onChange={(event) => change({ smallest_plate: Number(event.target.value) })}
          >
            {PLATE_SIZES.map((size) => (
              <option key={size} value={size}>
                {formatNumber(size)}
              </option>
            ))}
          </select>
        </label>
        <p>{t('cautions.title')}</p>
        <CautionChips selected={coach.cautions} onChange={(cautions) => change({ cautions })} />
        <p className="hint">{t('cautions.hint')}</p>
        <Check
          label="profile.firstWeight"
          hint="profile.firstWeightHint"
          checked={
            coach.first_weight_help ??
            (props.experience === 'beginner' || props.experience === 'up_to_year')
          }
          onChange={(first_weight_help) => change({ first_weight_help })}
        />
        <Check
          label="profile.keepAwake"
          checked={coach.keep_awake}
          onChange={(keep_awake) => change({ keep_awake })}
        />
        <Check
          label="profile.readiness"
          checked={coach.readiness}
          onChange={(readiness) => change({ readiness })}
        />
      </section>
      <section className="card">
        <h2>{t('profile.accent')}</h2>
        <div className="accents">
          {(Object.keys(ACCENTS) as (keyof typeof ACCENTS)[]).map((accent) => (
            <button
              key={accent}
              type="button"
              className="secondary"
              aria-pressed={(coach.accent ?? 'orange') === accent}
              onClick={() => {
                applyAccent(accent);
                change({ accent });
              }}
            >
              <i style={{ background: ACCENTS[accent] }} />
              {t(`accent.${accent}`)}
            </button>
          ))}
        </div>
      </section>
    </>
  );
}

function SettingsSections(props: { initial: Settings; experience: Profile['experience'] }) {
  const { initial } = props;
  const coach = useLoad(useCallback(() => getCoachSettings(), [])).data;
  const [settings, setSettings] = useState(initial);
  const [failed, setFailed] = useState(false);

  // Every change is saved at once; the server gets the whole object.
  const change = (part: Partial<SettingsData>) => {
    const next = { ...settings, ...part };
    setSettings(next);
    saveSettings(next).then(
      () => setFailed(false),
      () => setFailed(true),
    );
  };
  const number = (value: string, limit: number) => {
    const parsed = parseNumber(value);
    return parsed === null ? null : Math.min(limit, Math.max(0, Math.round(parsed)));
  };

  return (
    <>
      {failed && <p className="error">{t('notSaved')}</p>}
      {coach?.reserve_mode && (
        <Training
          initial={coach}
          reserve={settings.reserve}
          experience={props.experience}
          onReserve={(reserve) => change({ reserve })}
        />
      )}

      <section className="card">
        <h2>{t('profile.timer')}</h2>
        <Check
          label="profile.vibration"
          checked={settings.vibration}
          onChange={(vibration) => change({ vibration })}
        />
        <Check
          label="profile.botMessages"
          checked={settings.bot_messages}
          onChange={(bot_messages) => change({ bot_messages })}
        />
        {RESTS.map(([key, fallback, label]) => (
          <label key={key}>
            {t(label)}
            <input
              inputMode="numeric"
              defaultValue={settings[key] ?? ''}
              placeholder={`${settings[fallback]}`}
              onBlur={(event) => change({ [key]: number(event.target.value, 900) })}
            />
          </label>
        ))}
      </section>

      <section className="card" data-coach="addons">
        <h2>{t('profile.addons')}</h2>
        {SWITCHES.map(([key, label, hint, more]) => (
          <div key={key} className="addon">
            <Check
              label={label}
              hint={hint}
              checked={settings[key]}
              onChange={(value) => change({ [key]: value })}
            />
            <details className="more">
              <summary aria-label={t('profile.moreAbout', { name: t(label) })}>
                {t('profile.more')}
              </summary>
              {t(more)
                .split('\n')
                .map((line) => (
                  <p key={line}>{line}</p>
                ))}
            </details>
          </div>
        ))}
      </section>

      <details className="card">
        <summary>{t('profile.targets')}</summary>
        <p className="hint">{t('profile.targetsHint')}</p>
        {options<Muscle>('muscle').map((muscle) => (
          <label key={muscle} className="target">
            {t(`muscle.${muscle}`)}
            <input
              inputMode="numeric"
              defaultValue={settings.muscle_targets[muscle] ?? ''}
              onBlur={(event) => {
                const value = number(event.target.value, 60);
                const targets = { ...settings.muscle_targets };
                if (value) targets[muscle] = value;
                else delete targets[muscle];
                change({ muscle_targets: targets });
              }}
            />
          </label>
        ))}
      </details>
    </>
  );
}

function Questionnaire({ initial }: { initial: Profile }) {
  const [profile, setProfile] = useState(initial);
  const [status, setStatus] = useState<'idle' | 'saved' | 'failed'>('idle');

  const save = () =>
    saveProfile({ ...profile, onboarded: true }).then(
      () => setStatus('saved'),
      () => setStatus('failed'),
    );

  return (
    <details className="card">
      <summary>{t('profile.form')}</summary>
      <p className="hint">{t('profile.formHint')}</p>
      <ProfileForm
        profile={profile}
        fields={FIELDS}
        onChange={(change) => {
          setStatus('idle');
          setProfile((current) => ({ ...current, ...change }));
        }}
      />
      <details>
        <summary>{t('profile.me')}</summary>
        <ProfileForm
          profile={profile}
          fields={ABOUT_ME}
          onChange={(change) => {
            setStatus('idle');
            setProfile((current) => ({ ...current, ...change }));
          }}
        />
      </details>
      {status === 'failed' && <p className="error">{t('notSaved')}</p>}
      <button type="button" onClick={() => void save()}>
        {t(status === 'saved' ? 'saved' : 'save')}
      </button>
    </details>
  );
}

interface Props {
  onImport: () => void;
  /** Shows the first-run hints again, from the start. */
  onReplayHints?: () => void;
}

export function ProfileScreen({ onImport, onReplayHints }: Props) {
  const settings = useLoad(useCallback(() => getSettings(), []));
  const profile = useLoad(useCallback(() => getProfile(), []));
  const [exported, setExported] = useState<'idle' | 'sending' | 'sent' | 'failed'>('idle');

  if (settings.error !== undefined) return <LoadError onRetry={settings.reload} />;
  if (profile.error !== undefined) return <LoadError onRetry={profile.reload} />;
  if (!settings.data || !profile.data) return <Skeleton />;

  const send = () => {
    setExported('sending');
    exportData().then(
      () => setExported('sent'),
      () => setExported('failed'),
    );
  };

  return (
    <>
      <h1>{t('profile.title')}</h1>
      <Questionnaire initial={profile.data} />
      <SettingsSections initial={settings.data} experience={profile.data.experience} />
      <section className="card">
        <h2>{t('profile.data')}</h2>
        <button type="button" className="secondary" onClick={onImport}>
          {t('import.open')}
        </button>
        <button
          type="button"
          className="secondary"
          disabled={exported === 'sending'}
          onClick={send}
        >
          {t('profile.export')}
        </button>
        {exported === 'sent' && <p>{t('profile.exported')}</p>}
        {exported === 'failed' && <p className="error">{t('workout.failed')}</p>}
      </section>
      {onReplayHints && (
        <section className="card">
          <h2>{t('profile.hints')}</h2>
          <p className="hint">{t('profile.hintsText')}</p>
          <button type="button" className="secondary" onClick={onReplayHints}>
            {t('profile.replay')}
          </button>
        </section>
      )}
      <section className="card">
        <h2>{t('profile.about')}</h2>
        <p className="hint">{t('profile.aboutText', { version: APP_VERSION })}</p>
      </section>
    </>
  );
}
