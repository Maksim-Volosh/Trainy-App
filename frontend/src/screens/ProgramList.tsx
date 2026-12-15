import { useCallback } from 'react';

import { listPrograms, type Program } from '../api/client';
import { Cell, LoadError, Skeleton } from '../components';
import { t } from '../i18n';
import { Catalog } from './Catalog';
import { useLoad } from '../useLoad';

interface Props {
  version: number;
  /** null creates a new program. */
  onOpen: (id: number | null) => void;
  onLibrary: () => void;
  /** A program of the catalogue was taken. */
  onTaken: (program: Program) => void;
  onOpenExercise: (id: number) => void;
}

export function ProgramList({ version, onOpen, onLibrary, onTaken, onOpenExercise }: Props) {
  const load = useCallback(() => {
    void version;
    return listPrograms();
  }, [version]);
  const { data, error, reload } = useLoad(load);

  return (
    <>
      <h1>{t('programs.title')}</h1>
      <ul className="group">
        <li>
          <Cell title={t('library.open')} sub={t('library.sub')} onClick={onLibrary} />
        </li>
      </ul>
      {error !== undefined && <LoadError onRetry={reload} />}
      {error === undefined && data === undefined && <Skeleton />}
      {data?.length === 0 && <p className="hint">{t('programs.empty')}</p>}
      {data && data.length > 0 && (
        <ul className="group">
          {data.map((program) => (
            <li key={program.id}>
              <Cell
                title={<span className="cell-title">{program.name}</span>}
                sub={t('programs.days', { count: `${program.days}` })}
                value={
                  program.is_active && (
                    <span className="status growing">{t('programs.active')}</span>
                  )
                }
                onClick={() => onOpen(program.id)}
              />
            </li>
          ))}
        </ul>
      )}
      <ul className="group">
        <li>
          <Cell coach="new-program" title={t('programs.create')} onClick={() => onOpen(null)} />
        </li>
      </ul>
      <Catalog onTaken={onTaken} onOpenExercise={onOpenExercise} />
    </>
  );
}
