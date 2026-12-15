import { useState, type FormEvent } from 'react';

import { sendFeedback, type FeedbackKind } from '../api/client';
import { t } from '../i18n';
import { APP_VERSION } from './ProfileScreen';

const KINDS: FeedbackKind[] = ['bug', 'idea', 'question'];
const MAX_LENGTH = 2000;

/** One field and a kind: what the user writes reaches the owner as a message from the bot. */
export function Feedback({ onDone }: { onDone: () => void }) {
  const [kind, setKind] = useState<FeedbackKind>('bug');
  const [text, setText] = useState('');
  const [status, setStatus] = useState<'idle' | 'sending' | 'sent' | 'failed'>('idle');

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setStatus('sending');
    try {
      await sendFeedback(kind, text, APP_VERSION);
      setStatus('sent');
    } catch {
      setStatus('failed');
    }
  };

  if (status === 'sent') {
    return (
      <div className="stack">
        <h1>{t('feedback.thanks')}</h1>
        <p className="hint">{t('feedback.thanksText')}</p>
        <button type="button" onClick={onDone}>
          {t('close')}
        </button>
      </div>
    );
  }

  return (
    <form className="stack" onSubmit={(event) => void submit(event)}>
      <h1>{t('feedback.title')}</h1>
      <fieldset>
        <legend>{t('feedback.kind')}</legend>
        <div className="chips">
          {KINDS.map((value) => (
            <button
              key={value}
              type="button"
              className="chip"
              aria-pressed={kind === value}
              onClick={() => setKind(value)}
            >
              {t(`feedback.${value}`)}
            </button>
          ))}
        </div>
      </fieldset>
      <label>
        {t('feedback.text')}
        <textarea
          name="feedback"
          autoComplete="off"
          rows={6}
          value={text}
          maxLength={MAX_LENGTH}
          onChange={(event) => {
            setText(event.target.value);
            setStatus('idle');
          }}
        />
      </label>
      <p className="hint">{t('feedback.hint')}</p>
      {status === 'failed' && (
        <p className="error" role="alert">
          {t('feedback.failed')}
        </p>
      )}
      <button type="submit" disabled={!text.trim() || status === 'sending'}>
        {t('feedback.send')}
      </button>
    </form>
  );
}
