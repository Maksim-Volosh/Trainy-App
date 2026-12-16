import { t } from '../i18n';
import { SOURCES } from './sources';
import type { Source } from './types';

export const sourceById = (id: string): Source | undefined => SOURCES.find((s) => s.id === id);

/** One study: who and where, what it says, how far it was checked, and a link to the original. */
export function SourceItem({ source }: { source: Source }) {
  return (
    <li className="know-source">
      <a
        href={source.url}
        target="_blank"
        rel="noreferrer"
        aria-label={`${source.cite}. ${t('knowledge.open')}`}
      >
        {source.cite}
      </a>
      <p>{source.says}</p>
      <div className="know-source-meta">
        <span className={`status ${source.grade === 'C' ? 'plateau' : 'growing'}`}>
          {t(`knowledge.grade.${source.grade}`)}
        </span>
        <small>{t(`knowledge.checked.${source.checked}`)}</small>
      </div>
    </li>
  );
}
