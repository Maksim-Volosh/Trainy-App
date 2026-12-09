import { t } from './i18n';

export function Skeleton() {
  return (
    <div className="stack" aria-busy="true" aria-label={t('loading')}>
      <div className="skeleton skeleton-title" />
      <div className="skeleton" />
      <div className="skeleton" />
    </div>
  );
}

export function LoadError({ onRetry }: { onRetry: () => void }) {
  return (
    <div className="stack">
      <h2>{t('error.title')}</h2>
      <p className="hint">{t('error.text')}</p>
      <button type="button" onClick={onRetry}>
        {t('error.retry')}
      </button>
    </div>
  );
}
