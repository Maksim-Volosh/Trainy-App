import { getLanguage, t } from '../i18n';
import { SAYS_EN } from './sources.en';
import { SOURCES } from './sources';
import type { Source } from './types';

export const sourceById = (id: string): Source | undefined => SOURCES.find((s) => s.id === id);

/** What the source says in the language of the app; English falls back to Russian. */
export const saysOf = (source: Source): string =>
  getLanguage() === 'en' ? (SAYS_EN[source.id] ?? source.says) : source.says;

/** «и др.» is «et al.» in English. */
export const citeOf = (source: Source): string =>
  getLanguage() === 'en' ? source.cite.replace(' и др.', ' et al.') : source.cite;

/** One study: who and where, what it says, how far it was checked, and a link to the original. */
export function SourceItem({ source }: { source: Source }) {
  return (
    <li className="know-source">
      <a
        href={source.url}
        target="_blank"
        rel="noreferrer"
        aria-label={`${citeOf(source)}. ${t('knowledge.open')}`}
      >
        {citeOf(source)}
      </a>
      <p>{saysOf(source)}</p>
      <div className="know-source-meta">
        <span className={`status ${source.grade === 'C' ? 'plateau' : 'growing'}`}>
          {t(`knowledge.grade.${source.grade}`)}
        </span>
        <small>{t(`knowledge.checked.${source.checked}`)}</small>
      </div>
    </li>
  );
}
