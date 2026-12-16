import type { Language } from '../i18n';

/** How far a source was checked: the abstract was read / only the author's list / unreviewed preprint. */
export type Checked = 'abstract' | 'list' | 'preprint';
export type Grade = 'A' | 'B' | 'C';

export interface Source {
  id: string;
  cite: string;
  url: string;
  grade: Grade;
  checked: Checked;
  /** What the study says, in plain words (Russian for now). */
  says: string;
}

/** One block of an article body. */
export type Block =
  | { k: 'p'; text: string }
  | { k: 'h'; text: string }
  | { k: 'list'; items: string[] }
  | { k: 'trainy'; text: string }
  | { k: 'chart'; id: ChartId }
  | { k: 'terms'; items: { term: string; text: string }[] };

export type ChartId = 'protein' | 'fatigue' | 'returns';

/** Where the "Apply" button leads. */
export type ApplyTarget =
  | { to: 'settings'; section: 'rest' | 'targets' | 'coach' | 'workout' }
  | { to: 'programs' }
  | { to: 'library' };

export type Group = 'start' | 'basics' | 'training' | 'expert';

export interface ArticleText {
  title: string;
  /** The main point in one sentence. */
  lead: string;
  body: Block[];
  expert?: Block[];
  /** One line about where other reviews disagree (shown in the sources fold). */
  disagree?: string;
  applyLabel?: string;
}

export interface Article {
  id: string;
  group: Group;
  minutes: number;
  sources: string[];
  apply?: ApplyTarget;
  text: Partial<Record<Language, ArticleText>>;
}
