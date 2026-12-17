import { t } from '../i18n';

export type LegalDoc = 'privacy' | 'terms';

const SECTIONS = {
  privacy: [
    'who',
    'collect',
    'basis',
    'health',
    'share',
    'keep',
    'rights',
    'auto',
    'age',
    'safe',
    'changes',
  ],
  terms: ['what', 'who', 'health', 'age', 'rules', 'work', 'data', 'changes', 'law', 'contact'],
} as const;

/** The privacy policy and the terms: plain headings and paragraphs. */
export function Legal({ doc }: { doc: LegalDoc }) {
  return (
    <article className="stack legal">
      <h1>{t(`legal.${doc}`)}</h1>
      <p>{t(`legal.${doc}.lead`)}</p>
      <p className="hint">{t('legal.updated')}</p>
      {doc === 'privacy'
        ? SECTIONS.privacy.map((id) => (
            <section key={id}>
              <h2>{t(`privacy.${id}.h`)}</h2>
              <p>{t(`privacy.${id}.p`)}</p>
            </section>
          ))
        : SECTIONS.terms.map((id) => (
            <section key={id}>
              <h2>{t(`terms.${id}.h`)}</h2>
              <p>{t(`terms.${id}.p`)}</p>
            </section>
          ))}
    </article>
  );
}
