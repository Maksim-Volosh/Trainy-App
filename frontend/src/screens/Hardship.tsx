import { useRef, useState } from 'react';

import type { Hardship } from '../api/client';
import { Sheet } from '../components';
import { formatWeight } from '../format';
import { t } from '../i18n';

const REASONS: Hardship[] = ['no_energy', 'sick', 'no_time', 'discomfort'];

export const hardshipName = (reason: Hardship) => t(`hardship.${reason}`);

interface Props {
  /** "ease": a hard day; "remove": the exercise is about to be dropped. */
  mode: 'ease' | 'remove';
  /** A tenth and a fifth lighter than the working weight; null when nothing is lighter. */
  tiredWeight: number | null;
  sickWeight: number | null;
  /** Working sets still planned, to cut one when there is no time. */
  plannedSets: number;
  /** The weight is taken for the sets still to do; the reason is stored. */
  onEase: (reason: Hardship, weight: number | null, sets: number | null) => void;
  /** Dropped anyway, with the reason when it was named. */
  onRemove: (reason: Hardship | null) => void;
  /** Pain or discomfort: the exercise is replaced. */
  onReplace: () => void;
  /** The exercise is skipped for today. */
  onSkip: () => void;
  onClose: () => void;
}

/** Why the day is hard → what the program offers → the person confirms. */
export function HardshipSheet(props: Props) {
  const { mode, plannedSets } = props;
  const [reason, setReason] = useState<Hardship | null>(null);

  const weight = reason === 'no_energy' ? props.tiredWeight : props.sickWeight;
  const cut = reason === 'no_time' && plannedSets > 1;
  // Leaving with a reason chosen and nothing decided still keeps the reason.
  const settled = useRef(false);
  const done = (action: () => void) => () => {
    settled.current = true;
    props.onClose();
    action();
  };
  const close = () => {
    if (reason !== null && !settled.current) props.onEase(reason, null, null);
    props.onClose();
  };

  return (
    <Sheet title={t(mode === 'remove' ? 'hardship.removeTitle' : 'hardship.title')} onClose={close}>
      {reason === null ? (
        <>
          {REASONS.map((value) => (
            <button key={value} type="button" className="choice" onClick={() => setReason(value)}>
              <strong>{hardshipName(value)}</strong>
            </button>
          ))}
          {mode === 'remove' && (
            <>
              <hr />
              <button
                type="button"
                className="choice danger"
                onClick={done(() => props.onRemove(null))}
              >
                <strong>{t('hardship.skip')}</strong>
              </button>
            </>
          )}
        </>
      ) : (
        <>
          {reason === 'discomfort' && <p>{t('hardship.discomfortOffer')}</p>}
          {reason !== 'no_time' && reason !== 'discomfort' && weight !== null && (
            <p>
              {t(reason === 'sick' ? 'hardship.sickOffer' : 'hardship.noEnergyOffer', {
                weight: formatWeight(weight),
              })}
            </p>
          )}
          {reason !== 'no_time' && reason !== 'discomfort' && weight === null && (
            <p>{t('hardship.weightNone')}</p>
          )}
          {cut && <p>{t('hardship.noTimeOffer', { sets: String(plannedSets - 1) })}</p>}
          {reason === 'sick' && <p className="hint">{t('hardship.sickNote')}</p>}
          {reason === 'discomfort' && (
            <>
              <button type="button" className="choice primary" onClick={done(props.onReplace)}>
                <strong>{t('pain.replace')}</strong>
              </button>
              <button
                type="button"
                className="choice"
                onClick={done(() => {
                  props.onEase(reason, null, null);
                  props.onSkip();
                })}
              >
                <strong>{t('pain.stop')}</strong>
              </button>
            </>
          )}
          {weight !== null && reason !== 'no_time' && reason !== 'discomfort' && (
            <button
              type="button"
              className="choice primary"
              onClick={done(() => props.onEase(reason, weight, null))}
            >
              <strong>{t('hardship.take', { weight: formatWeight(weight) })}</strong>
            </button>
          )}
          {cut && (
            <button
              type="button"
              className="choice primary"
              onClick={done(() => props.onEase(reason, null, plannedSets - 1))}
            >
              <strong>{t('hardship.cut')}</strong>
            </button>
          )}
          <button
            type="button"
            className="choice"
            onClick={done(() => props.onEase(reason, null, null))}
          >
            <strong>{t('hardship.keep')}</strong>
          </button>
          {mode === 'remove' && (
            <button
              type="button"
              className="choice danger"
              onClick={done(() => props.onRemove(reason))}
            >
              <strong>{t('hardship.anyway')}</strong>
            </button>
          )}
        </>
      )}
    </Sheet>
  );
}
