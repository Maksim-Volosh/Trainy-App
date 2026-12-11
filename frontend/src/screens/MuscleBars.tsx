import { useCallback, useState } from 'react';

import { getProfile, type MuscleVolume } from '../api/client';
import { formatNumber } from '../format';
import { t } from '../i18n';
import { useLoad } from '../useLoad';

/** Weekly sets by the reviews of studies: it grows, grows clearly better, adds little. */
const CORRIDOR = [4, 10, 20];

export function MuscleBars({ muscles }: { muscles: MuscleVolume[] }) {
  const [open, setOpen] = useState<string>();
  const [help, setHelp] = useState(false);
  const load = useCallback(() => getProfile(), []);
  const { data: profile } = useLoad(load);
  // To keep fit, only the lower mark matters.
  const corridor = profile?.goal === 'fitness' ? CORRIDOR.slice(0, 1) : CORRIDOR;
  const shown = muscles.filter((m) => m.sets > 0 || m.target !== null || m.planned !== null);
  const idle = muscles.filter((m) => !shown.includes(m));
  const marks = (m: MuscleVolume) => (m.target === null ? corridor : [m.target]);
  const scale = Math.max(1, ...shown.map((m) => Math.max(m.sets, ...marks(m))));

  return (
    <section className="card">
      <h2>
        <button type="button" className="link" aria-expanded={help} onClick={() => setHelp(!help)}>
          {t('volume.title')} ⓘ
        </button>
      </h2>
      {help && <p className="hint">{t('volume.help')}</p>}
      {shown.map((m) => (
        <div key={m.muscle}>
          <button
            type="button"
            className="bar-row"
            aria-expanded={open === m.muscle}
            onClick={() => setOpen(open === m.muscle ? undefined : m.muscle)}
          >
            <span>{t(`muscle.${m.muscle}`)}</span>
            <span className="bar">
              <span style={{ width: `${(m.sets / scale) * 100}%` }} />
              {marks(m).map((sets) => (
                <i
                  key={sets}
                  data-sets={sets}
                  className={sets === CORRIDOR[2] && m.target === null ? 'soft' : undefined}
                  style={{ left: `${(sets / scale) * 100}%` }}
                />
              ))}
            </span>
            <small>
              {m.target === null
                ? t('volume.count', { count: formatNumber(m.sets) })
                : t('volume.of', { count: formatNumber(m.sets), target: `${m.target}` })}
              {m.planned !== null && (
                <>
                  <br />
                  {t('volume.planned', { count: formatNumber(m.planned) })}
                </>
              )}
            </small>
          </button>
          {open === m.muscle &&
            m.sources.map((source) => (
              <p key={source.name} className="hint">
                {source.name}: {formatNumber(source.sets)}
              </p>
            ))}
        </div>
      ))}
      {idle.length > 0 && (
        <p className="hint">
          {t('volume.empty', {
            muscles: idle.map((m) => t(`muscle.${m.muscle}`).toLowerCase()).join(', '),
          })}
        </p>
      )}
      <small>{t('volume.hint')}</small>
    </section>
  );
}
