import { getLanguage, setLanguage, type Language } from '../i18n';

const NAMES: Record<Language, string> = { ru: 'Русский', en: 'English' };

/**
 * The first start, before anything else: the language is asked once. The texts here are in both
 * languages on purpose, since nothing is chosen yet. The one Telegram suggests comes first.
 */
export function LanguageChoice() {
  const suggested = getLanguage();
  const order: Language[] = suggested === 'en' ? ['en', 'ru'] : ['ru', 'en'];
  return (
    <main className="screen">
      <h1>Язык / Language</h1>
      <p className="hint">Выбери язык приложения. Потом его можно сменить в профиле.</p>
      <p className="hint">
        Choose the language of the app. You can change it later in the profile.
      </p>
      {order.map((language, index) => (
        <button
          key={language}
          type="button"
          className={index === 0 ? undefined : 'secondary'}
          onClick={() => setLanguage(language)}
        >
          {NAMES[language]}
        </button>
      ))}
    </main>
  );
}
