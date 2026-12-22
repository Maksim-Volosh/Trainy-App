import { en } from './en';
import { ru } from './ru';
import { getUnit } from '../units';

export type TranslationKey = keyof typeof ru;
export type Language = 'ru' | 'en';

const STORAGE_KEY = 'trainy.language';
// The choice is a separate mark: a language saved by an older version does not count as chosen.
const CHOSEN_KEY = 'trainy.language.chosen';

function stored(): string | null {
  return typeof window === 'undefined' ? null : window.localStorage.getItem(STORAGE_KEY);
}

/** The bot asked the language already and passes it in the address of the app. */
function adoptLanguageFromBot(): void {
  if (typeof window === 'undefined') return;
  const saved = stored();
  const chosen =
    (saved === 'ru' || saved === 'en') && window.localStorage.getItem(CHOSEN_KEY) === '1';
  const fromBot = new URLSearchParams(window.location.search).get('lang');
  if (chosen || (fromBot !== 'ru' && fromBot !== 'en')) return;
  window.localStorage.setItem(STORAGE_KEY, fromBot);
  window.localStorage.setItem(CHOSEN_KEY, '1');
}

function initialLanguage(): Language {
  adoptLanguageFromBot();
  const saved = stored();
  if (saved === 'ru' || saved === 'en') return saved;
  // First start: the language of Telegram; Russian when it is not known.
  const code = (typeof window === 'undefined' ? undefined : window.Telegram)?.WebApp.initDataUnsafe
    ?.user?.language_code;
  if (!code) return 'ru';
  return /^(ru|uk|be|kk)/.test(code) ? 'ru' : 'en';
}

let language: Language = initialLanguage();

/** False on the very first start: the language is then asked once. */
export const hasChosenLanguage = (): boolean => {
  const saved = stored();
  return (saved === 'ru' || saved === 'en') && window.localStorage.getItem(CHOSEN_KEY) === '1';
};

export const getLanguage = (): Language => language;

/** The locale for dates and numbers. */
export const locale = (): string => (language === 'en' ? 'en-US' : 'ru-RU');

/** Texts are read when a screen is drawn, so the app starts over with the new language. */
/** Which form of a word goes with the number: «1 повторение», «2 повторения», «5 повторений». */
export function countForm(n: number): 'one' | 'few' | 'many' {
  if (language === 'en') return n === 1 ? 'one' : 'many';
  const last = n % 10;
  const tens = n % 100;
  if (last === 1 && tens !== 11) return 'one';
  return last >= 2 && last <= 4 && (tens < 12 || tens > 14) ? 'few' : 'many';
}

export function setLanguage(next: Language): void {
  window.localStorage.setItem(STORAGE_KEY, next);
  window.localStorage.setItem(CHOSEN_KEY, '1');
  language = next;
  window.location.reload();
}

/** «кг» or «lb», in the language of the app. */
export function unitLabel(): string {
  if (getUnit() === 'kg') return language === 'en' ? 'kg' : 'кг';
  return 'lb';
}

export function t(key: TranslationKey, params: Record<string, string> = {}): string {
  const text = (language === 'en' ? en[key] : undefined) ?? ru[key];
  const miles = getUnit() === 'lb';
  const all: Record<string, string> = {
    unit: unitLabel(),
    distance: miles ? (language === 'en' ? 'mi' : 'ми') : language === 'en' ? 'km' : 'км',
    distances: miles
      ? language === 'en'
        ? 'Miles'
        : 'Мили'
      : language === 'en'
        ? 'Kilometres'
        : 'Километры',
    ...params,
  };
  return text.replace(/\{(\w+)\}/g, (match, name: string) => all[name] ?? match);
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
