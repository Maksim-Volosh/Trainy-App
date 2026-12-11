import { useCallback } from 'react';

import { listPrograms } from '../api/client';
import { LoadError, Skeleton } from '../components';
import { t } from '../i18n';
import { useLoad } from '../useLoad';

interface Props {
  version: number;
  /** null creates a new program. */
  onOpen: (id: number | null) => void;
}

export function ProgramList({ version, onOpen }: Props) {
  const load = useCallback(() => {
    void version;
    return listPrograms();
  }, [version]);
  const { data, error, reload } = useLoad(load);

  return (
    <>
      <h1>{t('programs.title')}</h1>
      {error !== undefined && <LoadError onRetry={reload} />}
      {error === undefined && data === undefined && <Skeleton />}
      {data?.length === 0 && <p className="hint">{t('programs.empty')}</p>}
      <ul className="list">
        {data?.map((program) => (
          <li key={program.id}>
            <button type="button" className="item program-row" onClick={() => onOpen(program.id)}>
              <span>
                {program.name}
                <small>
                  {[
                    t('programs.days', { count: `${program.days}` }),
                    ...(program.is_active ? [t('programs.active')] : []),
                  ].join(' · ')}
                </small>
              </span>
              <span className="chevron" aria-hidden="true">
                ›
              </span>
            </button>
          </li>
        ))}
      </ul>
      <button data-coach="new-program" type="button" onClick={() => onOpen(null)}>
        {t('programs.create')}
      </button>
    </>
  );
}
