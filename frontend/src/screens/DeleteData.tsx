import { useState } from 'react';

import { deleteAccount, exportData } from '../api/client';
import { t } from '../i18n';

const forgetLocal = () => {
  localStorage.clear();
  sessionStorage.clear();
};

/** Export first, then the word, then everything of the user goes. */
export function DeleteData() {
  const [word, setWord] = useState('');
  const [exported, setExported] = useState<'idle' | 'sending' | 'sent' | 'failed'>('idle');
  const [state, setState] = useState<'idle' | 'deleting' | 'failed' | 'done'>('idle');

  const send = () => {
    setExported('sending');
    exportData().then(
      () => setExported('sent'),
      () => setExported('failed'),
    );
  };

  const remove = async () => {
    setState('deleting');
    try {
      await deleteAccount();
      forgetLocal();
      setState('done');
    } catch {
      setState('failed');
    }
  };

  if (state === 'done') {
    return (
      <div className="stack">
        <h1>{t('delete.doneTitle')}</h1>
        <p className="hint">{t('delete.doneText')}</p>
        <button type="button" onClick={() => window.Telegram?.WebApp.close()}>
          {t('delete.close')}
        </button>
      </div>
    );
  }

  const ready = word.trim().toLowerCase() === t('delete.word');
  return (
    <div className="stack">
      <h1>{t('delete.title')}</h1>
      <p>{t('delete.what')}</p>
      <div className="card">
        <p>{t('delete.export')}</p>
        <button
          type="button"
          className="secondary"
          disabled={exported === 'sending'}
          onClick={send}
        >
          {t('delete.exportButton')}
        </button>
        {exported === 'sent' && (
          <p className="hint" role="status">
            {t('delete.exported')}
          </p>
        )}
        {exported === 'failed' && (
          <p className="error" role="alert">
            {t('workout.failed')}
          </p>
        )}
      </div>
      <label>
        {t('delete.confirm')}
        <input
          name="confirm"
          spellCheck={false}
          value={word}
          autoCapitalize="none"
          autoComplete="off"
          onChange={(event) => setWord(event.target.value)}
        />
      </label>
      {state === 'failed' && (
        <p className="error" role="alert">
          {t('delete.failed')}
        </p>
      )}
      <button
        type="button"
        className="secondary danger"
        disabled={!ready || state === 'deleting'}
        onClick={() => void remove()}
      >
        {t('delete.button')}
      </button>
    </div>
  );
}
