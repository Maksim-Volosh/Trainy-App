import { useState } from 'react';

import {
  answerLimit,
  getCoachSettings,
  saveCoachSettings,
  type Area,
  type Limit,
} from '../api/client';
import { Chips, Sheet } from '../components';
import { today } from '../format';
import { t } from '../i18n';

const AREAS: Area[] = ['shoulder', 'elbow', 'wrist', 'knee', 'back', 'other'];
/** What can be watched all the time. */
export const CAUTIONS: Area[] = ['shoulder', 'elbow', 'wrist', 'knee', 'back'];

export const areaName = (area: Area) => t(`area.${area}`);

export function painText(area: Area, now: boolean): string {
  return t(now ? 'pain.now' : 'pain.last', { area: areaName(area).toLowerCase() });
}

/** What can be done with the exercise that hurts; going on as before is not offered. */
export interface PainChoices {
  replace: () => void;
  stop: () => void;
  /** Missing when there is nothing lighter to take. */
  easier?: () => void;
}

export function PainSheet(props: {
  /** Saves the place; the panel goes on only when it is stored. */
  onArea: (area: Area) => Promise<boolean>;
  /** None when the question is not about one exercise. */
  choices?: PainChoices;
  onClose: () => void;
}) {
  const { choices } = props;
  const [area, setArea] = useState<Area | null>(null);
  const [failed, setFailed] = useState(false);

  const select = (value: Area) => {
    setArea(value);
    setFailed(false);
    if (choices) return;
    // Without choices the place itself is the answer.
    void props.onArea(value).then((stored) => {
      if (!stored) setFailed(true);
      else props.onClose();
    });
  };
  // With choices nothing is stored until one is taken: a tap out of curiosity leaves no trace.
  const choose = (action: () => void) => () => {
    if (area === null) return;
    void props.onArea(area).then((stored) => {
      if (!stored) {
        setFailed(true);
        return;
      }
      props.onClose();
      action();
    });
  };

  return (
    <Sheet title={t('pain.title')} onClose={props.onClose}>
      <Chips
        name={t('pain.title')}
        values={AREAS}
        selected={area}
        label={areaName}
        onSelect={select}
      />
      {failed && <p className="error">{t('notSaved')}</p>}
      {area !== null && choices && (
        <>
          <h2>{t('pain.whatNow')}</h2>
          <button type="button" className="choice" onClick={choose(choices.replace)}>
            <strong>{t('pain.replace')}</strong>
            <small>{t('pain.replaceHint')}</small>
          </button>
          <button type="button" className="choice" onClick={choose(choices.stop)}>
            <strong>{t('pain.stop')}</strong>
            <small>{t('pain.stopHint')}</small>
          </button>
          {choices.easier && (
            <button type="button" className="choice" onClick={choose(choices.easier)}>
              <strong>{t('pain.easier')}</strong>
              <small>{t('pain.easierHint')}</small>
            </button>
          )}
        </>
      )}
      <p className="error">{t('pain.warning')}</p>
      <p className="hint">{t('pain.profileHint')}</p>
    </Sheet>
  );
}

export function CautionChips(props: { selected: Area[]; onChange: (areas: Area[]) => void }) {
  return (
    <div className="chips" role="group" aria-label={t('cautions.title')}>
      {CAUTIONS.map((area) => {
        const on = props.selected.includes(area);
        return (
          <button
            key={area}
            type="button"
            className="chip"
            aria-pressed={on}
            onClick={() =>
              props.onChange(
                on ? props.selected.filter((a) => a !== area) : [...props.selected, area],
              )
            }
          >
            {areaName(area)}
          </button>
        );
      })}
    </div>
  );
}

export function LimitCard({ limit, onDone }: { limit: Limit; onDone: () => void }) {
  const [failed, setFailed] = useState(false);
  const answer = (value: 'gone' | 'still') => {
    answerLimit(limit.id, value, today()).then(onDone, () => setFailed(true));
  };

  return (
    <div className="card">
      <p>{t('limit.ask', { area: areaName(limit.area) })}</p>
      {limit.exercise_name && <p className="hint">{limit.exercise_name}</p>}
      <div className="chips">
        <button type="button" className="chip" onClick={() => answer('gone')}>
          {t('limit.gone')}
        </button>
        <button type="button" className="chip" onClick={() => answer('still')}>
          {t('limit.still')}
        </button>
      </div>
      {failed && <p className="error">{t('notSaved')}</p>}
    </div>
  );
}

export function WhatsNew({ onDone }: { onDone: () => void }) {
  // Null until touched: what was chosen in the profile is not erased by "got it".
  const [cautions, setCautions] = useState<Area[] | null>(null);
  const [failed, setFailed] = useState(false);

  const save = () => {
    getCoachSettings()
      .then((coach) =>
        saveCoachSettings({
          ...coach,
          cautions: cautions ?? coach.cautions,
          seen_whats_new: true,
        }),
      )
      .then(onDone, () => setFailed(true));
  };

  return (
    <div className="card">
      <h2>{t('news.title')}</h2>
      <ul className="news">
        <li>{t('news.shortTime')}</li>
        <li>{t('news.pain')}</li>
        <li>{t('news.rest')}</li>
        <li>{t('news.superset')}</li>
      </ul>
      <p>{t('news.cautions')}</p>
      <CautionChips selected={cautions ?? []} onChange={setCautions} />
      <button
        type="button"
        className="chip"
        aria-pressed={cautions?.length === 0}
        onClick={() => setCautions([])}
      >
        {t('news.nothing')}
      </button>
      <button type="button" onClick={save}>
        {t('news.ok')}
      </button>
      {failed && <p className="error">{t('notSaved')}</p>}
    </div>
  );
}
