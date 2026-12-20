import { useCallback, useState } from 'react';

import { listPrograms, type Program } from '../api/client';
import { Cell, LoadError, Skeleton } from '../components';
import { KnowledgeList } from '../knowledge/KnowledgeList';
import { articles } from '../knowledge/articles';
import { useLessons } from '../knowledge/useLessons';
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
  onOpenArticle: (id: string) => void;
  onSources: () => void;
  onVideos: () => void;
  initial?: 'programs' | 'knowledge';
}

export function ProgramList({
  version,
  onOpen,
  onLibrary,
  onTaken,
  onOpenExercise,
  onOpenArticle,
  onSources,
  onVideos,
  initial,
}: Props) {
  const [section, setSection] = useState<'programs' | 'knowledge'>(initial ?? 'programs');
  const { read } = useLessons(version);
  const hasKnowledge = articles().length > 0;
  const load = useCallback(() => {
    void version;
    return listPrograms();
  }, [version]);
  const { data, error, reload } = useLoad(load);

  return (
    <>
      <h1>
        {hasKnowledge && section === 'knowledge' ? t('knowledge.seg.lessons') : t('programs.title')}
      </h1>
      {hasKnowledge && (
        <div
          className="seg two"
          role="group"
          aria-label={t('programs.title')}
          data-coach="knowledge"
        >
          <i
            aria-hidden="true"
            style={{ transform: `translateX(${section === 'knowledge' ? 100 : 0}%)` }}
          />
          <button
            type="button"
            aria-pressed={section === 'programs'}
            onClick={() => setSection('programs')}
          >
            {t('knowledge.seg.programs')}
          </button>
          <button
            type="button"
            aria-pressed={section === 'knowledge'}
            onClick={() => setSection('knowledge')}
          >
            {t('knowledge.seg.lessons')}
          </button>
        </div>
      )}
      {hasKnowledge && section === 'knowledge' ? (
        <div key="knowledge" className="seg-body">
          <KnowledgeList
            read={read}
            onOpen={onOpenArticle}
            onSources={onSources}
            onVideos={onVideos}
          />
        </div>
      ) : (
        <div key="programs" className={hasKnowledge ? 'seg-body' : undefined}>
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
        </div>
      )}
    </>
  );
}
