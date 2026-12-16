import type { Article } from './types';
import { BASICS } from './ru/basics';
import { EXPERT } from './ru/expert';
import { START } from './ru/start';
import { TRAINING } from './ru/training';

/** Ordered by group: the list numbers them in one row. */
export const ARTICLES_RU: Article[] = [...START, ...BASICS, ...TRAINING, ...EXPERT];
