import { t } from '../i18n';
import { Icon } from '../icons';

interface Props {
  steps: string[];
  mistakes: string[];
  tips: string[];
}

/** One folding list: steps with a line between the numbers, then the mistakes and the tips. */
export function Technique({ steps, mistakes, tips }: Props) {
  if (steps.length + mistakes.length + tips.length === 0) return null;
  return (
    <details className="technique-fold">
      <summary>{t('technique.title')}</summary>
      {steps.length > 0 && (
        <ol className="tech-steps">
          {steps.map((line) => (
            <li key={line}>{line}</li>
          ))}
        </ol>
      )}
      {mistakes.length > 0 && (
        <section className="tech-box mistakes">
          <h3>
            <span className="tech-mark">
              <Icon name="close" />
            </span>
            {t('technique.mistakes')}
          </h3>
          <ul>
            {mistakes.map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        </section>
      )}
      {tips.length > 0 && (
        <section className="tech-box tips">
          <h3>
            <span className="tech-mark">
              <Icon name="check" />
            </span>
            {t('technique.tips')}
          </h3>
          <ul>
            {tips.map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        </section>
      )}
    </details>
  );
}
