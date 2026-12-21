import { useCallback, useEffect, useState, type FormEvent } from 'react';

import {
  addBodyWeight,
  deleteBodyWeight,
  getBodyWeights,
  getProfile,
  saveProfile,
  type BodyWeight,
  type Profile,
} from '../api/client';
import { Cell, LoadError, Skeleton } from '../components';
import { formatDate, parseNumber, today, weightText } from '../format';
import { fromDisplay, toDisplay } from '../units';
import { t } from '../i18n';
import { useLoad } from '../useLoad';
import { LineChart } from './LineChart';
import { ProfileForm } from './ProfileForm';

const kg = (value: number) => t('mus.kg', { count: weightText(value) });

/** The row of the profile: the latest weight, a tap opens the journal. */
export function BodyWeightRow({ onOpen }: { onOpen: () => void }) {
  const [rows, setRows] = useState<BodyWeight[] | null>(null);
  useEffect(() => {
    let alive = true;
    getBodyWeights()
      .then((data) => alive && setRows(data))
      .catch(() => alive && setRows([]));
    return () => {
      alive = false;
    };
  }, []);
  const last = rows?.[rows.length - 1];
  return (
    <Cell
      icon="scale"
      title={t('weigh.row')}
      value={last ? kg(last.kg) : rows ? t('weigh.none') : undefined}
      onClick={onOpen}
    />
  );
}

/** Sex, year of birth and height: what the profile knows about the body besides the weight. */
function AboutBody() {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [status, setStatus] = useState<'idle' | 'saved' | 'failed'>('idle');
  useEffect(() => {
    let alive = true;
    getProfile()
      .then((data) => alive && setProfile(data))
      .catch(() => undefined);
    return () => {
      alive = false;
    };
  }, []);
  if (!profile) return null;
  const save = () =>
    saveProfile({ ...profile, onboarded: true }).then(
      () => setStatus('saved'),
      () => setStatus('failed'),
    );
  return (
    <section className="card">
      <h2>{t('profile.me')}</h2>
      <p className="hint">{t('profile.meHint')}</p>
      <ProfileForm
        profile={profile}
        fields={['sex', 'birth_year', 'height_cm']}
        onChange={(change) => {
          setStatus('idle');
          setProfile((current) => (current ? { ...current, ...change } : current));
        }}
      />
      {status === 'failed' && <p className="error">{t('notSaved')}</p>}
      <button type="button" onClick={() => void save()}>
        {t(status === 'saved' ? 'saved' : 'save')}
      </button>
    </section>
  );
}

/** The journal of weighings: the last weight, a field to add one, a graph and the list. */
export function BodyWeightScreen() {
  const load = useCallback(() => getBodyWeights(), []);
  const { data: loaded, error, reload } = useLoad(load);
  const [rows, setRows] = useState<BodyWeight[] | null>(null);
  const [text, setText] = useState('');
  const [invalid, setInvalid] = useState(false);
  const [picked, setPicked] = useState<number | undefined>();
  const [failed, setFailed] = useState(false);
  const list = rows ?? loaded;

  if (error !== undefined) return <LoadError onRetry={reload} />;
  if (!list) return <Skeleton />;

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    const typed = parseNumber(text);
    const value = typed === null ? null : fromDisplay(typed);
    if (value === null || value < 30 || value > 300) {
      setInvalid(true);
      return;
    }
    setInvalid(false);
    setFailed(false);
    try {
      setRows(await addBodyWeight(Math.round(value * 10) / 10, today()));
      setText('');
      setPicked(undefined);
    } catch {
      setFailed(true);
    }
  };

  const remove = async (id: number) => {
    try {
      setRows(await deleteBodyWeight(id));
      setPicked(undefined);
    } catch {
      setFailed(true);
    }
  };

  const at = Math.min(picked ?? list.length - 1, list.length - 1);
  const last = list[list.length - 1];
  const change = list.length > 1 ? last.kg - list[0].kg : null;

  return (
    <div className="stack">
      <h1>{t('weigh.title.page')}</h1>
      <AboutBody />
      <form className="card" onSubmit={(event) => void submit(event)}>
        <p className="xg-value">
          <span>{t('weigh.now')}</span>
          <strong>{last ? kg(last.kg) : '—'}</strong>
        </p>
        <label>
          {t('weigh.kg')}
          <input
            name="weight"
            inputMode="decimal"
            autoComplete="off"
            value={text}
            aria-invalid={invalid}
            onChange={(event) => setText(event.target.value)}
          />
        </label>
        {invalid && (
          <p className="error" role="alert">
            {t('weigh.invalid', { min: weightText(30), max: weightText(300) })}
          </p>
        )}
        {failed && (
          <p className="error" role="alert">
            {t('workout.failed')}
          </p>
        )}
        <button type="submit">{t('weigh.add')}</button>
        <p className="hint">{t('weigh.hint')}</p>
      </form>
      {list.length < 2 ? (
        <p className="hint">{t('weigh.empty')}</p>
      ) : (
        <section className="card">
          <LineChart
            rows={list.map((row) => ({
              id: row.id,
              day: row.weighed_on,
              value: toDisplay(row.kg),
            }))}
            picked={at}
            onPick={setPicked}
            label={`${t('weigh.chart')}: ${kg(list[0].kg)} → ${kg(last.kg)}`}
          />
          <p className="xg-value" aria-live="polite">
            <strong>{kg(list[at].kg)}</strong>
            <span>{formatDate(list[at].weighed_on)}</span>
          </p>
          {change !== null && (
            <p className="week-row">
              <small>{t('weigh.change')}</small>
              <small>
                {change > 0 ? '+' : ''}
                {weightText(change)} {t('weigh.unit')}
              </small>
            </p>
          )}
        </section>
      )}
      {list.length > 0 && (
        <>
          <h2 className="label">{t('weigh.history')}</h2>
          <ul className="group">
            {[...list].reverse().map((row) => (
              <li key={row.id} className="weigh-row">
                <span>
                  <strong>{kg(row.kg)}</strong>
                  <small>{formatDate(row.weighed_on)}</small>
                </span>
                <button
                  type="button"
                  className="secondary danger"
                  onClick={() => void remove(row.id)}
                >
                  {t('weigh.remove')}
                </button>
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}
