import { useState } from 'react';

import { t } from './i18n';
import { shareCard, type Card } from './share';

/** Opens the story editor of Telegram with a picture of the card. */
export function ShareButton({ card }: { card: Card }) {
  const [problem, setProblem] = useState<'share.unsupported' | 'share.failed'>();
  const [busy, setBusy] = useState(false);
  const share = () => {
    setBusy(true);
    setProblem(undefined);
    shareCard(card).then(
      (opened) => {
        if (!opened) setProblem('share.unsupported');
        setBusy(false);
      },
      () => {
        setProblem('share.failed');
        setBusy(false);
      },
    );
  };
  return (
    <>
      <button type="button" className="secondary" disabled={busy} onClick={share}>
        {t('share.button')}
      </button>
      {problem && <p className="error">{t(problem)}</p>}
    </>
  );
}
