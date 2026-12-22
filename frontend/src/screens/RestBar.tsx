import { useEffect, useLayoutEffect, useRef, useState } from 'react';

import { adjustRest, restSeen, skipRest, type Workout } from '../api/client';
import { formatClock } from '../format';
import { t } from '../i18n';
import { haptic } from '../telegram';
import { restLeft } from './rest';
import { slideInMainButton } from './slideIn';
import { useNow } from './useNow';

/** After this long the bot has removed its message and the bar is not news. */
const OVER_SHOWN_SECONDS = 600;
/** The bot needs a moment to send the message before it can be removed. */
const SEND_DELAY_SECONDS = 2;
/** The line about the pulse is shown for this many rests, then it is only noise. */
const PULSE_HINT_TIMES = 6;
const PULSE_KEY = 'trainy.pulseHint';

interface Props {
  rest: NonNullable<Workout['rest']>;
  clockOffsetMs: number;
  vibration: boolean;
  onChanged: () => void;
}

/** The room under the page, there only while the bar is; the main button floats after it. */
function BarSpace() {
  useLayoutEffect(
    () => () => {
      // Before the next frame is drawn, but after the bar has left the page.
      requestAnimationFrame(slideInMainButton);
    },
    [],
  );
  return <div className="restbar-space" />;
}

export function RestBar({ rest, clockOffsetMs, vibration, onChanged }: Props) {
  const now = useNow(250);
  const left = restLeft(rest.ends_at, clockOffsetMs, now);
  const [closed, setClosed] = useState<string>();
  const buzzed = useRef<string>(undefined);
  const wasRunning = useRef(false);
  const [showPulse] = useState(() => Number(localStorage.getItem(PULSE_KEY)) < PULSE_HINT_TIMES);
  useEffect(() => {
    localStorage.setItem(PULSE_KEY, `${Number(localStorage.getItem(PULSE_KEY)) + 1}`);
  }, []);

  useEffect(() => {
    if (left > 0) {
      wasRunning.current = true;
      return;
    }
    // Vibrate once, and only for a countdown that ended on this screen.
    if (wasRunning.current && buzzed.current !== rest.ends_at && vibration) haptic('success');
    buzzed.current = rest.ends_at;
    wasRunning.current = false;
  }, [left, rest.ends_at, vibration]);

  // Any touch or scroll after the end means the message of the bot was noticed.
  const over = left <= -SEND_DELAY_SECONDS;
  useEffect(() => {
    if (!over) return;
    const seen = () => {
      stop();
      restSeen().catch(() => undefined);
    };
    const stop = () => {
      window.removeEventListener('pointerdown', seen);
      window.removeEventListener('scroll', seen);
    };
    window.addEventListener('pointerdown', seen);
    window.addEventListener('scroll', seen);
    return stop;
  }, [over, rest.ends_at]);

  if (left <= -OVER_SHOWN_SECONDS || closed === rest.ends_at) return null;

  const change = (action: Promise<void>) => void action.then(onChanged, onChanged);

  return (
    <>
      <BarSpace />
      <aside
        data-coach="rest"
        className={left > 0 ? 'restbar' : 'restbar over'}
        aria-label={t('rest.title')}
      >
        {left > 0 ? (
          <>
            <div className="rest-dial">
              <svg viewBox="0 0 72 72" aria-hidden="true">
                <circle className="rest-track" cx="36" cy="36" r="31" />
                <circle
                  className="rest-ring"
                  cx="36"
                  cy="36"
                  r="31"
                  pathLength="100"
                  strokeDasharray="100"
                  strokeDashoffset={100 - Math.min(100, Math.max(0, (left / rest.seconds) * 100))}
                />
              </svg>
              <strong role="timer">{formatClock(left)}</strong>
            </div>
            <button type="button" onClick={() => change(adjustRest(-15))}>
              {t('rest.minus')}
            </button>
            <button type="button" onClick={() => change(adjustRest(15))}>
              {t('rest.plus')}
            </button>
            <button type="button" onClick={() => change(skipRest())}>
              {t('rest.skip')}
            </button>
            {showPulse && <small className="rest-hint">{t('rest.pulse')}</small>}
          </>
        ) : (
          <>
            <strong>{t('rest.over')}</strong>
            <button type="button" onClick={() => setClosed(rest.ends_at)}>
              {t('rest.close')}
            </button>
          </>
        )}
      </aside>
    </>
  );
}
