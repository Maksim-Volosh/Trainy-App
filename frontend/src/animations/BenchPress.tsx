import { useEffect, useState } from 'react';
import { t } from '../i18n';

/** Muscles that work are blue; the rest of the body is grey. */
const MUSCLE = '#4aa3ff';
const BODY = '#9aa0aa';
const BODY_DARK = '#6d727b';
const BAR = '#d9dce1';

const SHOULDER = { x: 126, y: 150 };
const UPPER = 40;
const FOREARM = 42;
const TOP = 78;
const BOTTOM = 128;
const PERIOD = 3600;

/** The elbow of a two-link arm from the shoulder to the wrist, bent towards the feet. */
function elbow(wrist: { x: number; y: number }) {
  const dx = wrist.x - SHOULDER.x;
  const dy = wrist.y - SHOULDER.y;
  const d = Math.min(Math.hypot(dx, dy), UPPER + FOREARM - 0.01);
  const along = (UPPER ** 2 - FOREARM ** 2 + d ** 2) / (2 * d);
  const across = Math.sqrt(Math.max(UPPER ** 2 - along ** 2, 0));
  const ux = dx / d;
  const uy = dy / d;
  return {
    x: SHOULDER.x + ux * along + uy * across,
    y: SHOULDER.y + uy * along - ux * across,
  };
}

/** Phase 0..1 of the bar: 0 at the top, 1 on the chest, slow down and fast up. */
function barPhase(time: number): number {
  const p = (time % PERIOD) / PERIOD;
  if (p < 0.2) return 0;
  if (p < 0.6) return (1 - Math.cos(((p - 0.2) / 0.4) * Math.PI)) / 2;
  if (p < 0.65) return 1;
  return (1 + Math.cos(((p - 0.65) / 0.35) * Math.PI)) / 2;
}

/** The barbell bench press as a side view: the bar goes down to the chest and up, the chest, front
 * delts and triceps are blue. Without motion (reduced motion) it stands at the top. */
export function BenchPress() {
  const [phase, setPhase] = useState(0);

  useEffect(() => {
    if (window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) return;
    let frame = 0;
    const start = performance.now();
    const tick = (now: number) => {
      setPhase(barPhase(now - start));
      frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, []);

  const wrist = { x: SHOULDER.x + 6, y: TOP + (BOTTOM - TOP) * phase };
  const joint = elbow(wrist);
  const flex = 0.35 + 0.65 * phase;

  return (
    <svg
      className="exercise-animation"
      viewBox="40 44 270 200"
      role="img"
      aria-label={t('animation.benchPress')}
    >
      <rect x="60" y="176" width="250" height="16" rx="6" fill="#3a3d44" />
      <rect x="92" y="192" width="8" height="40" fill="#3a3d44" />
      <rect x="270" y="192" width="8" height="40" fill="#3a3d44" />
      <rect x="40" y="232" width="320" height="4" rx="2" fill="#2a2c31" />
      {/* the legs: thigh, shin, foot on the floor */}
      <polyline
        points="206,160 258,150 266,226"
        fill="none"
        stroke={BODY_DARK}
        strokeWidth="20"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <ellipse cx="276" cy="230" rx="16" ry="5" fill={BODY_DARK} />
      {/* the torso and the head */}
      <rect x="92" y="140" width="130" height="36" rx="18" fill={BODY} />
      <circle cx="76" cy="152" r="15" fill={BODY} />
      {/* the chest */}
      <ellipse cx="138" cy="152" rx="26" ry="14" fill={MUSCLE} opacity={0.45 + 0.5 * flex} />
      {/* the arm: triceps on the back of the upper arm, front delt on the shoulder */}
      <polyline
        points={`${SHOULDER.x},${SHOULDER.y} ${joint.x},${joint.y} ${wrist.x},${wrist.y}`}
        fill="none"
        stroke={BODY}
        strokeWidth="13"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <line
        x1={SHOULDER.x}
        y1={SHOULDER.y}
        x2={joint.x}
        y2={joint.y}
        stroke={MUSCLE}
        strokeWidth="9"
        strokeLinecap="round"
        opacity={0.4 + 0.5 * flex}
      />
      <circle cx={SHOULDER.x} cy={SHOULDER.y} r="11" fill={MUSCLE} opacity={0.5 + 0.4 * flex} />
      {/* the bar seen from the end: the plate and the grip */}
      <circle cx={wrist.x} cy={wrist.y} r="22" fill="#23252a" stroke={BAR} strokeWidth="3" />
      <circle cx={wrist.x} cy={wrist.y} r="5" fill={BAR} />
    </svg>
  );
}
