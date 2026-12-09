import { ru } from './ru';

export type TranslationKey = keyof typeof ru;

export function t(key: TranslationKey, params: Record<string, string> = {}): string {
  return ru[key].replace(/\{(\w+)\}/g, (match, name: string) => params[name] ?? match);
}
