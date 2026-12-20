import { useEffect, useRef } from 'react';

import { Cell } from '../components';
import { getLanguage, t } from '../i18n';
import { Icon } from '../icons';
import { articles, findArticle } from './articles';
import { Chart } from './charts';
import { SourceItem, sourceById } from './SourceItem';
import type { ApplyTarget, Block } from './types';
import { useLessons } from './useLessons';

function Blocks({ blocks }: { blocks: Block[] }) {
  return (
    <>
      {blocks.map((block, index) => {
        switch (block.k) {
          case 'p':
            return <p key={index}>{block.text}</p>;
          case 'h':
            return <h3 key={index}>{block.text}</h3>;
          case 'list':
            return (
              <ul key={index} className="know-list">
                {block.items.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            );
          case 'trainy':
            return (
              <aside key={index} className="card know-trainy">
                <h3 className="label">{t('knowledge.trainy')}</h3>
                <p>{block.text}</p>
              </aside>
            );
          case 'chart':
            return <Chart key={index} id={block.id} />;
          case 'terms':
            return (
              <dl key={index} className="know-terms">
                {block.items.map((item) => (
                  <div key={item.term}>
                    <dt>{item.term}</dt>
                    <dd>{item.text}</dd>
                  </div>
                ))}
              </dl>
            );
        }
      })}
    </>
  );
}

interface Props {
  id: string;
  onOpen: (id: string) => void;
  onApply: (target: ApplyTarget) => void;
}

export function ArticleScreen({ id, onOpen, onApply }: Props) {
  const { read, mark: onRead } = useLessons();
  const isRead = read?.includes(id) ?? false;
  const end = useRef<HTMLDivElement>(null);
  // An article counts as read when its very end has come into view.
  useEffect(() => {
    const node = end.current;
    if (isRead || read === null || !node || typeof IntersectionObserver === 'undefined') return;
    const watcher = new IntersectionObserver((entries) => {
      if (entries.some((entry) => entry.isIntersecting)) {
        watcher.disconnect();
        onRead(id);
      }
    });
    watcher.observe(node);
    return () => watcher.disconnect();
  }, [id, isRead, read, onRead]);
  const article = findArticle(id);
  const text = article?.text[getLanguage()];
  if (!article || !text) return <p className="hint">{t('knowledge.missing')}</p>;

  const list = articles();
  const next = list[list.findIndex((a) => a.id === id) + 1];
  const nextText = next?.text[getLanguage()];
  const sources = article.sources.flatMap((s) => sourceById(s) ?? []);

  return (
    <article className="know-article">
      <h1>{text.title}</h1>
      <p className="hint">{t('knowledge.minutes', { count: `${article.minutes}` })}</p>
      <section className="card know-lead">
        <h2 className="label">
          <Icon name="bulb" /> {t('knowledge.lead')}
        </h2>
        <p>{text.lead}</p>
      </section>
      <div className="know-body">
        <Blocks blocks={text.body} />
      </div>
      {article.apply && (
        <ul className="group">
          <li>
            <Cell
              title={text.applyLabel ?? t('knowledge.apply')}
              onClick={() => onApply(article.apply as ApplyTarget)}
            />
          </li>
        </ul>
      )}
      {text.expert && (
        <details className="technique-fold">
          <summary>{t('knowledge.expert')}</summary>
          <div className="know-body">
            <Blocks blocks={text.expert} />
          </div>
        </details>
      )}
      {sources.length > 0 && (
        <details className="know-small">
          <summary>{t('knowledge.sources')}</summary>
          {text.disagree && <p className="know-disagree">{text.disagree}</p>}
          <ul className="know-sources">
            {sources.map((source) => (
              <SourceItem key={source.id} source={source} />
            ))}
          </ul>
        </details>
      )}
      {next && nextText && (
        <ul className="group">
          <li>
            <Cell
              title={t('knowledge.next', { title: nextText.title })}
              onClick={() => {
                onRead(id);
                onOpen(next.id);
              }}
            />
          </li>
        </ul>
      )}
      <div ref={end} aria-hidden="true" />
    </article>
  );
}
