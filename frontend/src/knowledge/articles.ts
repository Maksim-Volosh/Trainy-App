import type { Article } from './types';
import { getLanguage } from '../i18n';
import { ARTICLES_RU } from './articles.ru';

export const ALL_ARTICLES: Article[] = ARTICLES_RU;

/** Articles that exist in the language of the app (English comes later). */
export const articles = (): Article[] => ALL_ARTICLES.filter((a) => a.text[getLanguage()]);

export const findArticle = (id: string): Article | undefined => articles().find((a) => a.id === id);
