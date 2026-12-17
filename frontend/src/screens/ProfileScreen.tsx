/** A short list of sections; each row opens its own screen. */
import { useCallback, useEffect, useState, type ReactNode } from 'react';

import {
  exportData,
  getCoachSettings,
  getProfile,
  getSettings,
  saveCoachSettings,
  saveProfile,
  saveSettings,
  type Area,
  type CoachSettings,
  type Muscle,
  type Profile,
  type ReserveMode,
  type Settings,
  type SettingsData,
} from '../api/client';
import { ACCENTS, applyAccent, applyBlueCups } from '../accent';
import { BodyWeightRow } from './BodyWeight';
import { Cell, LoadError, Skeleton } from '../components';
import { parseNumber, weightText } from '../format';
import { fromDisplay, getUnit, setUnit } from '../units';
import type { IconName } from '../icons';
import { getLanguage, options, setLanguage, t, unitLabel, type TranslationKey } from '../i18n';
import { addToHome, canAddToHome } from '../telegram';
import { useLoad } from '../useLoad';
import { ProfileForm, type ProfileField } from './ProfileForm';
import { areaName, CautionChips } from './Pain';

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

type SaveCoach = (part: Partial<CoachSettings>) => void;

/** Every change is saved at once; the server gets the whole object. */
function CoachCard(props: {
  initial: CoachSettings;
  children: (coach: CoachSettings, change: SaveCoach) => ReactNode;
}) {
  const [coach, setCoach] = useState(props.initial);
  const [failed, setFailed] = useState(false);
  const change: SaveCoach = (part) => {
    const next = { ...coach, ...part };
    setCoach(next);
    saveCoachSettings(next).then(
      () => setFailed(false),
      () => setFailed(true),
    );
  };

  return (
    <section className="card">
      {failed && <p className="error">{t('notSaved')}</p>}
      {props.children(coach, change)}
    </section>
  );
}

/** The older switch, known to the previous version too: off means the mode "never". */
const reserveMode = (coach: CoachSettings, reserve: boolean): ReserveMode =>
  coach.reserve_mode === 'auto' && !reserve ? 'never' : coach.reserve_mode;

function Gym({ coach, change }: { coach: CoachSettings; change: SaveCoach }) {
  return (
    <>
      <label>
        {t('profile.bar')}
        <input
          inputMode="decimal"
          defaultValue={weightText(coach.bar_weight)}
          onBlur={(event) => {
            const typed = parseNumber(event.target.value);
            const bar = typed === null ? null : fromDisplay(typed);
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
              {weightText(size)}
            </option>
          ))}
        </select>
      </label>
    </>
  );
}

type SaveSettings = (part: Partial<SettingsData>) => void;

/** The settings of the app, saved at once like those of the coach. */
function SettingsCard(props: {
  initial: Settings;
  coachMark?: string;
  children: (settings: Settings, change: SaveSettings) => ReactNode;
}) {
  const [settings, setSettings] = useState(props.initial);
  const [failed, setFailed] = useState(false);
  const change: SaveSettings = (part) => {
    const next = { ...settings, ...part };
    setSettings(next);
    saveSettings(next).then(
      () => setFailed(false),
      () => setFailed(true),
    );
  };

  return (
    <section className="card" data-coach={props.coachMark}>
      {failed && <p className="error">{t('notSaved')}</p>}
      {props.children(settings, change)}
    </section>
  );
}

// The hours a reminder can be set to: not in the night.
const REMINDER_HOURS = Array.from({ length: 16 }, (_, index) => index + 6);

const number = (value: string, limit: number) => {
  const parsed = parseNumber(value);
  return parsed === null ? null : Math.min(limit, Math.max(0, Math.round(parsed)));
};

function Workout(props: {
  coach: CoachSettings;
  change: SaveCoach;
  settings: Settings;
  experience: Profile['experience'];
}) {
  const { coach, change, settings } = props;
  const [reserve, setReserve] = useState(settings.reserve);
  const [failed, setFailed] = useState(false);

  return (
    <>
      {failed && <p className="error">{t('notSaved')}</p>}
      <label>
        {t('profile.reserve')}
        <select
          value={reserveMode(coach, reserve)}
          onChange={(event) => {
            const next = event.target.value as ReserveMode;
            change({ reserve_mode: next });
            setReserve(next !== 'never');
            saveSettings({ ...settings, reserve: next !== 'never' }).then(
              () => setFailed(false),
              () => setFailed(true),
            );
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
      <Check
        label="profile.blueCups"
        hint="profile.blueCupsHint"
        checked={coach.blue_cups}
        onChange={(blue_cups) => {
          applyBlueCups(blue_cups);
          change({ blue_cups });
        }}
      />
      <Check
        label="profile.secondaryMuscles"
        hint="profile.secondaryMusclesHint"
        checked={coach.secondary_muscles}
        onChange={(secondary_muscles) => change({ secondary_muscles })}
      />
      <Check
        label="profile.lastSetRest"
        hint="profile.lastSetRestHint"
        checked={coach.last_set_rest}
        onChange={(last_set_rest) => change({ last_set_rest })}
      />
      {coach.last_set_rest && <LastSetRestSeconds coach={coach} change={change} />}
      <Check
        label="profile.weighReminder"
        hint="profile.weighReminderHint"
        checked={coach.weigh_reminder}
        onChange={(weigh_reminder) => change({ weigh_reminder })}
      />
      <Check
        label="profile.reminder"
        hint="profile.reminderHint"
        checked={coach.reminder}
        onChange={(reminder) =>
          change({ reminder, timezone: Intl.DateTimeFormat().resolvedOptions().timeZone })
        }
      />
      {coach.reminder && (
        <label>
          {t('profile.reminderHour')}
          <select
            value={coach.reminder_hour}
            onChange={(event) =>
              change({
                reminder_hour: Number(event.target.value),
                timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
              })
            }
          >
            {REMINDER_HOURS.map((hour) => (
              <option key={hour} value={hour}>
                {`${hour}:00`}
              </option>
            ))}
          </select>
        </label>
      )}
      <Check
        label="profile.summary"
        hint="profile.summaryHint"
        checked={coach.weekly_summary}
        onChange={(weekly_summary) =>
          change({ weekly_summary, timezone: Intl.DateTimeFormat().resolvedOptions().timeZone })
        }
      />
      <Check
        label="profile.progressMessages"
        hint="profile.progressMessagesHint"
        checked={coach.progress_messages}
        onChange={(progress_messages) => change({ progress_messages })}
      />
      {coach.weekly_summary && (
        <>
          <label>
            {t('profile.summaryDay')}
            <select
              value={coach.summary_day}
              onChange={(event) => change({ summary_day: Number(event.target.value) })}
            >
              {([1, 2, 3, 4, 5, 6, 7] as const).map((day) => (
                <option key={day} value={day}>
                  {t(`weekday.${day}`)}
                </option>
              ))}
            </select>
          </label>
          <label>
            {t('profile.summaryHour')}
            <select
              value={coach.summary_hour}
              onChange={(event) => change({ summary_hour: Number(event.target.value) })}
            >
              {REMINDER_HOURS.map((hour) => (
                <option key={hour} value={hour}>
                  {`${hour}:00`}
                </option>
              ))}
            </select>
          </label>
        </>
      )}
    </>
  );
}

function Rest({ settings, change }: { settings: Settings; change: SaveSettings }) {
  return (
    <>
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
      <p className="hint">{t('profile.restHint')}</p>
    </>
  );
}

/** How much longer to rest before the last set: a number of seconds, saved when the field is left. */
function LastSetRestSeconds({ coach, change }: { coach: CoachSettings; change: SaveCoach }) {
  const [seconds, setSeconds] = useState(`${coach.last_set_rest_seconds}`);
  const save = () => {
    const typed = Math.round(Number(seconds.replace(',', '.')));
    const value = Number.isFinite(typed) && typed > 0 ? Math.min(600, Math.max(15, typed)) : 60;
    setSeconds(`${value}`);
    if (value !== coach.last_set_rest_seconds) change({ last_set_rest_seconds: value });
  };
  return (
    <label>
      {t('profile.lastSetRestSeconds')}
      <input
        inputMode="numeric"
        value={seconds}
        onChange={(event) => setSeconds(event.target.value)}
        onBlur={save}
      />
    </label>
  );
}

function Switches({ settings, change }: { settings: Settings; change: SaveSettings }) {
  return (
    <>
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
    </>
  );
}

function Targets({ settings, change }: { settings: Settings; change: SaveSettings }) {
  return (
    <>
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
    </>
  );
}

function Questionnaire({ initial, onSaved }: { initial: Profile; onSaved: () => void }) {
  const [profile, setProfile] = useState(initial);
  const [status, setStatus] = useState<'idle' | 'saved' | 'failed'>('idle');
  const update = (change: Partial<Profile>) => {
    setStatus('idle');
    setProfile((current) => ({ ...current, ...change }));
  };

  const save = () =>
    saveProfile({ ...profile, onboarded: true }).then(
      () => {
        setStatus('saved');
        onSaved();
      },
      () => setStatus('failed'),
    );

  return (
    <section className="card">
      <p className="hint">{t('profile.formHint')}</p>
      <ProfileForm profile={profile} fields={FIELDS} onChange={update} />
      <details>
        <summary>{t('profile.me')}</summary>
        <ProfileForm profile={profile} fields={ABOUT_ME} onChange={update} />
      </details>
      {status === 'failed' && <p className="error">{t('notSaved')}</p>}
      <button type="button" onClick={() => void save()}>
        {t(status === 'saved' ? 'saved' : 'save')}
      </button>
    </section>
  );
}

const TITLES = {
  about: 'profile.sectionAbout',
  gym: 'profile.sectionGym',
  care: 'profile.sectionCare',
  workout: 'profile.sectionWorkout',
  rest: 'profile.sectionRest',
  coach: 'profile.addons',
  accent: 'profile.accent',
  targets: 'profile.targets',
  language: 'profile.language',
} as const;
export type SettingsSection = keyof typeof TITLES;

const SECTION_ICONS: Record<SettingsSection, IconName> = {
  about: 'user',
  gym: 'dumbbell',
  care: 'shield',
  workout: 'sliders',
  rest: 'timer',
  coach: 'bulb',
  accent: 'palette',
  targets: 'target',
  language: 'swap',
};

function useData(version: number) {
  const settings = useLoad(
    useCallback(() => {
      void version;
      return getSettings();
    }, [version]),
  );
  const profile = useLoad(
    useCallback(() => {
      void version;
      return getProfile();
    }, [version]),
  );
  const coach = useLoad(
    useCallback(() => {
      void version;
      return getCoachSettings();
    }, [version]),
  );
  return { settings, profile, coach };
}

/** Language and weight unit live on the device and the app starts over when one changes. */
function LanguageAndUnits() {
  return (
    <section className="card">
      <fieldset>
        <legend>{t('profile.languageLabel')}</legend>
        {(['ru', 'en'] as const).map((language) => (
          <button
            key={language}
            type="button"
            className="chip"
            aria-pressed={getLanguage() === language}
            onClick={() => getLanguage() !== language && setLanguage(language)}
          >
            {t(`language.${language}`)}
          </button>
        ))}
      </fieldset>
      <fieldset>
        <legend>{t('profile.unitLabel')}</legend>
        {(['kg', 'lb'] as const).map((unit) => (
          <button
            key={unit}
            type="button"
            className="chip"
            aria-pressed={getUnit() === unit}
            onClick={() => getUnit() !== unit && setUnit(unit)}
          >
            {t(`unit.${unit}`)}
          </button>
        ))}
      </fieldset>
      <p className="hint">{t('profile.unitHint')}</p>
    </section>
  );
}

/** One section of the profile, on its own screen. */
export function SettingsScreen({
  section,
  onSaved,
}: {
  section: SettingsSection;
  onSaved: () => void;
}) {
  // Loaded once: what is being typed is never replaced.
  const { settings, profile, coach } = useData(0);
  const needsCoach = ['gym', 'care', 'workout', 'accent'].includes(section);
  const failed = [settings, profile, ...(needsCoach ? [coach] : [])].find(
    (load) => load.error !== undefined,
  );
  if (failed) return <LoadError onRetry={failed.reload} />;
  if (!settings.data || !profile.data || (needsCoach && !coach.data)) return <Skeleton />;

  const app = settings.data;
  const experience = profile.data.experience;
  const body = () => {
    switch (section) {
      case 'about':
        return <Questionnaire initial={profile.data!} onSaved={onSaved} />;
      case 'language':
        return <LanguageAndUnits />;
      case 'rest':
        return (
          <SettingsCard initial={app}>
            {(value, change) => <Rest settings={value} change={change} />}
          </SettingsCard>
        );
      case 'coach':
        return (
          <SettingsCard initial={app}>
            {(value, change) => <Switches settings={value} change={change} />}
          </SettingsCard>
        );
      case 'targets':
        return (
          <SettingsCard initial={app}>
            {(value, change) => <Targets settings={value} change={change} />}
          </SettingsCard>
        );
      default:
        return (
          <CoachCard initial={coach.data!}>
            {(value, change) => {
              if (section === 'gym') return <Gym coach={value} change={change} />;
              if (section === 'workout') {
                return (
                  <Workout coach={value} change={change} settings={app} experience={experience} />
                );
              }
              if (section === 'care') {
                return (
                  <>
                    <p>{t('cautions.title')}</p>
                    <CautionChips
                      cautions={value.cautions}
                      excluded={value.excluded}
                      onChange={(care) => change(care)}
                    />
                    <p className="hint">{t('cautions.hint')}</p>
                  </>
                );
              }
              return (
                <div className="accents">
                  {(Object.keys(ACCENTS) as (keyof typeof ACCENTS)[]).map((accent) => (
                    <button
                      key={accent}
                      type="button"
                      className="secondary"
                      aria-pressed={(value.accent ?? 'blue') === accent}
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
              );
            }}
          </CoachCard>
        );
    }
  };

  return (
    <>
      <h1>{t(TITLES[section])}</h1>
      {body()}
    </>
  );
}

/** Pages of the profile that are not settings: written by hand, not in a form. */
export type ProfilePage = 'feedback' | 'bodyWeight' | 'deleteData' | 'privacy' | 'terms' | 'admin';

interface Props {
  version: number;
  onSection: (section: SettingsSection) => void;
  onImport: () => void;
  isAdmin: boolean;
  onPage: (page: ProfilePage) => void;
  /** Shows the first-run hints again, from the start. */
  onReplayHints?: () => void;
}

export function ProfileScreen({
  version,
  onSection,
  onImport,
  isAdmin,
  onPage,
  onReplayHints,
}: Props) {
  const { settings, profile, coach } = useData(version);
  const [exported, setExported] = useState<'idle' | 'sending' | 'sent' | 'failed'>('idle');
  const [homeOffer, setHomeOffer] = useState(false);
  useEffect(() => {
    void canAddToHome().then(setHomeOffer);
  }, []);

  // The summary comes at the user's own hour, so the bot has to know their time zone.
  const known = coach.data;
  useEffect(() => {
    if (known && !known.timezone) {
      void saveCoachSettings({
        ...known,
        timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
      }).catch(() => undefined);
    }
  }, [known]);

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

  const app = settings.data;
  const { goal, days_per_week: days } = profile.data;
  // The values are a glance; a section opens even while one is unknown.
  const own = coach.data?.reserve_mode ? coach.data : undefined;
  const cautions: Area[] = own?.cautions ?? [];
  const mode = own && RESERVE_MODES.find(([value]) => value === reserveMode(own, app.reserve))?.[1];
  const rows: [SettingsSection, string | undefined | false][] = [
    [
      'about',
      [goal && t(`goal.${goal}`).toLowerCase(), days && t('profile.perWeek', { count: `${days}` })]
        .filter(Boolean)
        .join(', '),
    ],
    [
      'gym',
      own &&
        t('profile.gymValue', {
          bar: weightText(own.bar_weight),
          plate: weightText(own.smallest_plate),
        }),
    ],
    [
      'care',
      own &&
        (cautions.map((area) => areaName(area).toLowerCase()).join(', ') ||
          t('news.nothing').toLowerCase()),
    ],
    ['workout', mode && t('profile.workoutValue', { mode: t(mode).toLowerCase() })],
    [
      'rest',
      t('profile.restValue', {
        times: RESTS.map(([key, fallback]) => app[key] ?? app[fallback]).join(' / '),
      }),
    ],
    [
      'coach',
      t('profile.onValue', {
        count: `${SWITCHES.filter(([key]) => app[key]).length}`,
        total: `${SWITCHES.length}`,
      }),
    ],
  ];

  return (
    <>
      <h1>{t('profile.title')}</h1>
      <ul className="group">
        {rows.map(([section, value]) => (
          <li key={section}>
            <Cell
              icon={SECTION_ICONS[section]}
              coach={section === 'coach' ? 'addons' : section === 'gym' ? 'profile-gym' : undefined}
              title={t(TITLES[section])}
              value={value}
              onClick={() => onSection(section)}
            />
          </li>
        ))}
        <li>
          <Cell
            icon="swap"
            title={t('profile.language')}
            value={`${t(`language.${getLanguage()}`)}, ${unitLabel()}`}
            onClick={() => onSection('language')}
          />
        </li>
        <li>
          <Cell
            icon="palette"
            title={t('profile.accent')}
            value={
              own && (
                <span className="dot">
                  <i style={{ background: ACCENTS[own.accent ?? 'blue'] }} />
                  {t(`accent.${own.accent ?? 'blue'}`).toLowerCase()}
                </span>
              )
            }
            onClick={() => onSection('accent')}
          />
        </li>
      </ul>
      <ul className="group">
        <li>
          <BodyWeightRow onOpen={() => onPage('bodyWeight')} />
        </li>
        <li>
          <Cell icon="upload" coach="profile-import" title={t('import.open')} onClick={onImport} />
        </li>
        <li>
          <Cell
            icon="download"
            title={t('profile.export')}
            sub={
              exported === 'sent' ? (
                t('profile.exported')
              ) : exported === 'failed' ? (
                <span className="error">{t('workout.failed')}</span>
              ) : undefined
            }
            disabled={exported === 'sending'}
            onClick={send}
          />
        </li>
        {homeOffer && (
          <li>
            <Cell
              icon="home"
              title={t('profile.home')}
              sub={t('profile.homeSub')}
              onClick={() => {
                addToHome();
                setHomeOffer(false);
              }}
            />
          </li>
        )}
        {onReplayHints && (
          <li>
            <Cell icon="replay" title={t('profile.replay')} onClick={onReplayHints} />
          </li>
        )}
      </ul>
      <ul className="group">
        <li>
          <Cell
            icon="chat"
            title={t('feedback.row')}
            sub={t('feedback.rowSub')}
            onClick={() => onPage('feedback')}
          />
        </li>
        <li>
          <Cell icon="doc" title={t('legal.privacy')} onClick={() => onPage('privacy')} />
        </li>
        <li>
          <Cell icon="doc" title={t('legal.terms')} onClick={() => onPage('terms')} />
        </li>
        {isAdmin && (
          <li>
            <Cell icon="user" title={t('admin.row')} onClick={() => onPage('admin')} />
          </li>
        )}
        <li>
          <Cell
            icon="trash"
            title={t('delete.row')}
            sub={t('delete.rowSub')}
            onClick={() => onPage('deleteData')}
          />
        </li>
      </ul>
      <p className="hint">{t('profile.aboutText', { version: APP_VERSION })}</p>
    </>
  );
}
