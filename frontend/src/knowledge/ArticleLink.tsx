import { getLanguage, t } from '../i18n';
import { findArticle } from './articles';
import { openArticle } from './open';

/**
 * «Learn more» under an explanation, or with `named` the title of the article itself;
 * nothing where the article does not exist in the language.
 */
export function ArticleLink({
  id,
  named = false,
  label,
}: {
  id: string;
  named?: boolean;
  /** Own words on the button instead of the title. */
  label?: string;
}) {
  const article = findArticle(id);
  if (!article) return null;
  const title = article.text[getLanguage()]?.title;
  return (
    <button type="button" className="link start" onClick={() => openArticle(id)}>
      {label ?? (named && title ? title : t('knowledge.more'))}
    </button>
  );
}
