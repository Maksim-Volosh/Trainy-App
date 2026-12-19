import { useState } from 'react';

import { acceptConsent } from '../api/client';
import { t, type TranslationKey } from '../i18n';
import { haptic } from '../telegram';
import { useBackButton } from '../useBackButton';
import { Legal, type LegalDoc } from './Legal';

/** The terms and the privacy policy share one box: it sends both, so the server records both. */
const ITEMS = [
  { id: 'legal', docs: ['terms', 'privacy'] },
  { id: 'health', docs: [] },
  { id: 'age', docs: [] },
] as const satisfies readonly { id: string; docs: readonly LegalDoc[] }[];

type Id = (typeof ITEMS)[number]['id'];
const NONE: Record<Id, boolean> = { legal: false, health: false, age: false };

/**
 * The first screen after signing in, and again whenever the documents change: every item is a
 * separate box that starts empty, and the app opens only when all of them are ticked.
 */
export function Consent({ version, onDone }: { version: string; onDone: () => void }) {
  const [agreed, setAgreed] = useState<Record<Id, boolean>>(NONE);
  const [reading, setReading] = useState<LegalDoc | null>(null);
  const [state, setState] = useState<'idle' | 'saving' | 'error'>('idle');
  const all = ITEMS.every((item) => agreed[item.id]);

  useBackButton(reading ? () => setReading(null) : null);

  if (reading) {
    return (
      <main className="screen">
        <Legal doc={reading} />
        <button type="button" onClick={() => setReading(null)}>
          {t('consent.back')}
        </button>
      </main>
    );
  }

  const submit = () => {
    if (!all || state === 'saving') return;
    setState('saving');
    acceptConsent({
      version,
      terms: agreed.legal,
      privacy: agreed.legal,
      health: agreed.health,
      age: agreed.age,
    }).then(
      () => {
        haptic('success');
        onDone();
      },
      () => setState('error'),
    );
  };

  return (
    <main className="screen consent-screen">
      <h1>{t('consent.title')}</h1>
      <p>{t('consent.intro')}</p>
      <ul className="consent-list">
        {ITEMS.map((item) => (
          <li key={item.id}>
            <label className="check">
              <input
                type="checkbox"
                checked={agreed[item.id]}
                onChange={(event) =>
                  setAgreed((current) => ({ ...current, [item.id]: event.target.checked }))
                }
              />
              <span>{t(`consent.${item.id}` as TranslationKey)}</span>
            </label>
            {item.docs.length > 0 && (
              <div className="consent-links">
                {item.docs.map((doc) => (
                  <button key={doc} type="button" className="link" onClick={() => setReading(doc)}>
                    {t(`legal.${doc}` as TranslationKey)}
                  </button>
                ))}
              </div>
            )}
          </li>
        ))}
      </ul>
      <p className="hint">{t('legal.updated')}</p>
      {state === 'error' && (
        <p role="alert" className="error">
          {t('consent.error')}
        </p>
      )}
      <button type="button" disabled={!all || state === 'saving'} onClick={submit}>
        {t('consent.submit')}
      </button>
    </main>
  );
}
