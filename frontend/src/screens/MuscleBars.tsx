import { useState } from 'react';

import type { MuscleVolume } from '../api/client';
import { formatNumber } from '../format';
import { t } from '../i18n';

export function MuscleBars({ muscles }: { muscles: MuscleVolume[] }) {
  const [open, setOpen] = useState<string>();
  const shown = muscles.filter((m) => m.sets > 0 || m.target !== null || m.planned !== null);
  const idle = muscles.filter((m) => !shown.includes(m));
  const scale = Math.max(1, ...shown.map((m) => Math.max(m.sets, m.target ?? 0)));

  return (
    <section className="card">
      <h2>{t('volume.title')}</h2>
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
              {m.target !== null && <i style={{ left: `${(m.target / scale) * 100}%` }} />}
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
