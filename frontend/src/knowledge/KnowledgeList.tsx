import { Cell } from '../components';
import { Icon } from '../icons';
import { getLanguage, t } from '../i18n';
import type { TranslationKey } from '../i18n';
import { articles } from './articles';
import { TEASERS } from './teasers';
import type { Group } from './types';

const GROUPS: { group: Group; title: TranslationKey }[] = [
  { group: 'start', title: 'knowledge.group.start' },
  { group: 'basics', title: 'knowledge.group.basics' },
  { group: 'training', title: 'knowledge.group.training' },
  { group: 'expert', title: 'knowledge.group.expert' },
];

interface Props {
  /** Ids of read articles; null while they are not known. */
  read: string[] | null;
  onOpen: (id: string) => void;
  onSources: () => void;
  onVideos: () => void;
}

/** The path: articles in one order, numbered through all groups. */
export function KnowledgeList({ read, onOpen, onSources, onVideos }: Props) {
  const list = articles();
  const done = list.filter((a) => read?.includes(a.id)).length;

  return (
    <>
      <p className="hint">{t('knowledge.intro')}</p>
      <div className="know-progress">
        <span>{t('knowledge.progress', { done: `${done}`, total: `${list.length}` })}</span>
        <i
          role="progressbar"
          aria-valuemin={0}
          aria-valuemax={list.length}
          aria-valuenow={done}
          aria-hidden={read === null}
        >
          <b style={{ width: `${list.length ? (done / list.length) * 100 : 0}%` }} />
        </i>
      </div>
      {GROUPS.map(({ group, title }) => {
        const items = list.filter((a) => a.group === group);
        if (items.length === 0) return null;
        const start = list.findIndex((a) => a.group === group);
        return (
          <section key={group}>
            <h2 className="label">{t(title)}</h2>
            <ul className="group numbered" style={{ counterReset: `lift ${start}` }}>
              {items.map((article) => {
                const text = article.text[getLanguage()];
                const isRead = read?.includes(article.id) ?? false;
                return (
                  <li key={article.id}>
                    <Cell
                      title={text?.title}
                      sub={`${t('knowledge.minutes', { count: `${article.minutes}` })} · ${TEASERS[article.id]?.[getLanguage()] ?? text?.lead}`}
                      value={
                        isRead && (
                          <span
                            className="know-done"
                            role="img"
                            aria-label={t('knowledge.readMark')}
                          >
                            <Icon name="check" />
                          </span>
                        )
                      }
                      onClick={() => onOpen(article.id)}
                    />
                  </li>
                );
              })}
            </ul>
          </section>
        );
      })}
      <ul className="group">
        <li>
          <Cell icon="doc" title={t('knowledge.allSources')} onClick={onSources} />
        </li>
        <li>
          <Cell icon="play" title={t('knowledge.videos')} onClick={onVideos} />
        </li>
      </ul>
    </>
  );
}
