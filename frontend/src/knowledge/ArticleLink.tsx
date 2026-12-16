import { t } from '../i18n';
import { findArticle } from './articles';
import { openArticle } from './open';

/** «Learn more» under an explanation; nothing where the article does not exist in the language. */
export function ArticleLink({ id }: { id: string }) {
  if (!findArticle(id)) return null;
  return (
    <button type="button" className="link start" onClick={() => openArticle(id)}>
      {t('knowledge.more')}
    </button>
  );
}
