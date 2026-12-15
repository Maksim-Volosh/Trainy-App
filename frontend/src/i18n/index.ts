import { ru } from './ru';

export type TranslationKey = keyof typeof ru;

export function t(key: TranslationKey, params: Record<string, string> = {}): string {
  return ru[key].replace(/\{(\w+)\}/g, (match, name: string) => params[name] ?? match);
}

type Prefix =
  | 'muscle'
  | 'equipment'
  | 'movement'
  | 'weightType'
  | 'recordType'
  | 'breakReason'
  | 'replaceReason'
  | 'experience'
  | 'goal'
  | 'sex';

/** All values of one enum, in the order they are listed in the dictionary. */
export function options<T extends string>(prefix: Prefix): T[] {
  return Object.keys(ru)
    .filter((key) => key.startsWith(`${prefix}.`))
    .map((key) => key.slice(prefix.length + 1) as T);
}
