import { getLanguage } from '../i18n';
import { ARTICLES_RU } from './articles.ru';
import { BASICS_EN } from './en/basics';
import { EXPERT_EN } from './en/expert';
import { START_EN } from './en/start';
import { TRAINING_EN } from './en/training';
import type { Article, ArticleText } from './types';

const ENGLISH: Record<string, ArticleText> = {
  ...START_EN,
  ...BASICS_EN,
  ...TRAINING_EN,
  ...EXPERT_EN,
};

/** The Russian articles with their English texts where they exist. */
export const ALL_ARTICLES: Article[] = ARTICLES_RU.map((article) => ({
  ...article,
  text: { ...article.text, ...(ENGLISH[article.id] ? { en: ENGLISH[article.id] } : {}) },
}));

/** Articles that exist in the language of the app. */
export const articles = (): Article[] => ALL_ARTICLES.filter((a) => a.text[getLanguage()]);

export const findArticle = (id: string): Article | undefined => articles().find((a) => a.id === id);
