import type { Block, ChartId } from './types';

export const p = (text: string): Block => ({ k: 'p', text });
export const h = (text: string): Block => ({ k: 'h', text });
export const list = (...items: string[]): Block => ({ k: 'list', items });
export const trainy = (text: string): Block => ({ k: 'trainy', text });
export const chart = (id: ChartId): Block => ({ k: 'chart', id });
export const terms = (...items: [string, string][]): Block => ({
  k: 'terms',
  items: items.map(([term, text]) => ({ term, text })),
});
