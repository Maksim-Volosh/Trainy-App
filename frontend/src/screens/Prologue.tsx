import { useEffect, useRef, useState, type ReactNode, type TouchEvent } from 'react';

import { Icon, type IconName } from '../icons';
import { t, type TranslationKey } from '../i18n';
import { haptic } from '../telegram';
import { track } from '../track';
import { useStages } from './scene';

/** The very first screen: who this is, in a few words, and one button. */
export function Welcome({ onStart }: { onStart: () => void }) {
  return (
    <main className="screen welcome">
      <h1>{t('onboarding.title')}</h1>
      <p>{t('onboarding.welcome')}</p>
      <button type="button" onClick={onStart}>
        {t('onboarding.start')}
      </button>
    </main>
  );
}

const on = (shown: boolean) => (shown ? 'on' : undefined);

/** "How much to take": last time 12, 12, 12 and the number on the bar moves up. */
const WEIGHT_TIMES = [450, 690, 930, 1440, 1980] as const;
function WeightScene({ stage }: { stage: number }) {
  return (
    <div className="demo-card">
      <small className="hint">{t('scene.weight.name')}</small>
      <div className="demo-last">
        <span>{t('scene.weight.last')}</span>
        {[12, 12, 12].map((reps, index) => (
          <b key={index} className={on(stage > index)}>
            {reps}
          </b>
        ))}
      </div>
      <div className="demo-target">
        <span className="demo-roll">
          <span className={stage >= 4 ? 'old gone' : 'old'}>57,5</span>
          <span className={stage >= 4 ? 'new in' : 'new'}>60</span>
        </span>
        <strong>{t('scene.weight.unit')}</strong>
      </div>
      <p className={`demo-why ${on(stage >= 5) ?? ''}`}>{t('scene.weight.why')}</p>
    </div>
  );
}

/** "Remembers breaks": a gap on the chart, a softer return and the way back. */
const GAP_TIMES = [420, 1020, 1440, 2160] as const;
function GapScene({ stage }: { stage: number }) {
  return (
    <div className="demo-card chart">
      <div className="chart-box">
        <svg viewBox="0 0 300 150" aria-hidden="true">
          <line className="grid" x1="10" x2="290" y1="40" y2="40" />
          <line className="grid" x1="10" x2="290" y1="90" y2="90" />
          <line className="grid" x1="10" x2="290" y1="140" y2="140" />
          <rect
            className={`band ${on(stage >= 2) ?? ''}`}
            x="128"
            y="12"
            width="62"
            height="128"
            rx="8"
          />
          <path className={`ghost ${on(stage >= 3) ?? ''}`} d="M125 66 H290" />
          <path
            className={`draw ${on(stage >= 1) ?? ''}`}
            pathLength="100"
            d="M10 104 L40 96 L70 86 L100 76 L125 66"
          />
          <path
            className={`draw late ${on(stage >= 3) ?? ''}`}
            pathLength="100"
            d="M190 98 L222 86 L256 74 L290 64"
          />
        </svg>
        <span className={`demo-chip gap ${on(stage >= 2) ?? ''}`}>{t('scene.gap.chip')}</span>
        <span className={`demo-chip back ${on(stage >= 3) ?? ''}`}>{t('scene.gap.start')}</span>
      </div>
      <p className={`demo-why ${on(stage >= 4) ?? ''}`}>{t('scene.gap.note')}</p>
    </div>
  );
}

/** "Notices a plateau": the line goes flat, a chip says since when, advice slides up. */
const PLATEAU_TIMES = [420, 1080, 1620, 2160] as const;
function PlateauScene({ stage }: { stage: number }) {
  return (
    <div className="demo-card chart">
      <div className="chart-box">
        <svg viewBox="0 0 300 150" aria-hidden="true">
          <line className="grid" x1="10" x2="290" y1="40" y2="40" />
          <line className="grid" x1="10" x2="290" y1="90" y2="90" />
          <line className="grid" x1="10" x2="290" y1="140" y2="140" />
          <path className={`shelf ${on(stage >= 2) ?? ''}`} d="M130 66 H290" />
          <path
            className={`draw ${on(stage >= 1) ?? ''}`}
            pathLength="100"
            d="M10 118 L50 102 L90 86 L130 66 L170 64 L210 65 L250 64 L290 65"
          />
        </svg>
        <span className={`demo-chip flat ${on(stage >= 3) ?? ''}`}>{t('scene.plateau.chip')}</span>
      </div>
      <div className={`demo-advice ${on(stage >= 4) ?? ''}`}>
        <Icon name="bulb" />
        <span>
          <b>{t('scene.plateau.title')}</b>
          {t('scene.plateau.advice')}
        </span>
      </div>
    </div>
  );
}

/** "Your time": the workout shrinks to the time there is, and what is left is what matters. */
const TIME_TIMES = [480, 1020, 1620, 2160] as const;
const LIFTS: TranslationKey[] = [
  'scene.time.l1',
  'scene.time.l2',
  'scene.time.l3',
  'scene.time.l4',
  'scene.time.l5',
];
function TimeScene({ stage }: { stage: number }) {
  return (
    <div className="demo-card">
      <div className="demo-time">
        <span className="demo-minutes">
          <span className={stage >= 2 ? 'old gone' : 'old'}>{t('scene.time.before')}</span>
          <span className={stage >= 2 ? 'new in' : 'new'}>{t('scene.time.after')}</span>
        </span>
        <span className="demo-slider">
          <i className={on(stage >= 2)} />
        </span>
      </div>
      <ol className="demo-lifts">
        {LIFTS.map((key, index) => (
          <li key={key} className={index >= 3 && stage >= 3 ? 'cut' : undefined}>
            <span>{String(index + 1).padStart(2, '0')}</span>
            {t(key)}
          </li>
        ))}
      </ol>
      <span className={`demo-chip done ${on(stage >= 4) ?? ''}`}>{t('scene.time.done')}</span>
    </div>
  );
}

/** "Not just a diary": the trainer and the four rules it keeps. */
const RULES_TIMES = [420, 690, 960, 1230] as const;
const RULES: { icon: IconName; text: TranslationKey }[] = [
  { icon: 'target', text: 'scene.rules.counts' },
  { icon: 'bulb', text: 'scene.rules.explains' },
  { icon: 'user', text: 'scene.rules.you' },
  { icon: 'shield', text: 'scene.rules.pain' },
];
function RulesScene({ stage }: { stage: number }) {
  return (
    <div className="demo-rules">
      <ul>
        {RULES.map((rule, index) => (
          <li key={rule.text} className={on(stage > index)}>
            <span className="cell-icon">
              <Icon name={rule.icon} />
            </span>
            {t(rule.text)}
          </li>
        ))}
      </ul>
    </div>
  );
}

const SLIDES: {
  title: TranslationKey;
  text: TranslationKey;
  times: readonly number[];
  scene: (stage: number) => ReactNode;
}[] = [
  {
    title: 'tour.weight.title',
    text: 'tour.weight.text',
    times: WEIGHT_TIMES,
    scene: (stage) => <WeightScene stage={stage} />,
  },
  {
    title: 'tour.gap.title',
    text: 'tour.gap.text',
    times: GAP_TIMES,
    scene: (stage) => <GapScene stage={stage} />,
  },
  {
    title: 'tour.plateau.title',
    text: 'tour.plateau.text',
    times: PLATEAU_TIMES,
    scene: (stage) => <PlateauScene stage={stage} />,
  },
  {
    title: 'tour.time.title',
    text: 'tour.time.text',
    times: TIME_TIMES,
    scene: (stage) => <TimeScene stage={stage} />,
  },
  {
    title: 'tour.rules.title',
    text: 'tour.rules.text',
    times: RULES_TIMES,
    scene: (stage) => <RulesScene stage={stage} />,
  },
];

const SWIPE_PIXELS = 48;

function Slide(props: { index: number; active: boolean; replay: number }) {
  const slide = SLIDES[props.index];
  const stage = useStages(props.active, slide.times, props.replay);
  return (
    <section
      className="slide"
      // What is not on view is out of reach for focus and for a reader.
      inert={!props.active}
      aria-label={t('tour.dots', { number: `${props.index + 1}`, count: `${SLIDES.length}` })}
    >
      <h1>{t(slide.title)}</h1>
      <div className="scene" aria-hidden="true">
        {slide.scene(stage)}
      </div>
      <p>{t(slide.text)}</p>
    </section>
  );
}

/** Five scenes you page through; the last leads to the questions. */
export function Tour({ onDone }: { onDone: () => void }) {
  const [index, setIndex] = useState(0);
  const [replay, setReplay] = useState(0);
  const touch = useRef<{ x: number; y: number }>(undefined);
  const last = index === SLIDES.length - 1;

  const show = (to: number) => {
    if (to < 0 || to >= SLIDES.length || to === index) return;
    haptic('tap');
    setIndex(to);
  };
  const next = () => {
    if (!last) return show(index + 1);
    track('tour_done');
    onDone();
  };

  useEffect(() => track('tour_start'), []);

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'ArrowRight') show(index + 1);
      if (event.key === 'ArrowLeft') show(index - 1);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  });

  const start = (event: TouchEvent) => {
    touch.current = { x: event.touches[0].clientX, y: event.touches[0].clientY };
  };
  const end = (event: TouchEvent) => {
    const from = touch.current;
    touch.current = undefined;
    if (!from) return;
    const x = event.changedTouches[0].clientX - from.x;
    const y = event.changedTouches[0].clientY - from.y;
    if (Math.abs(x) > SWIPE_PIXELS && Math.abs(x) > Math.abs(y) * 1.5)
      show(index + (x < 0 ? 1 : -1));
  };

  return (
    <main className="screen tour" onTouchStart={start} onTouchEnd={end}>
      <div
        className="track"
        style={{ transform: `translateX(${-index * 100}%)` }}
        onClick={() => setReplay((value) => value + 1)}
      >
        {SLIDES.map((slide, position) => (
          <Slide key={slide.title} index={position} active={position === index} replay={replay} />
        ))}
      </div>
      <div className="tour-bar">
        <div className="tour-dots" role="group" aria-label={t('tour.title')}>
          {SLIDES.map((slide, position) => (
            <button
              key={slide.title}
              type="button"
              aria-label={t('tour.dots', { number: `${position + 1}`, count: `${SLIDES.length}` })}
              aria-current={position === index ? 'step' : undefined}
              onClick={() => show(position)}
            />
          ))}
        </div>
        <button type="button" onClick={next}>
          {t(last ? 'tour.go' : 'tour.next')}
          {!last && <Icon name="chevronRight" />}
        </button>
        {!last && (
          <button
            type="button"
            className="secondary"
            onClick={() => {
              track('tour_skip', `${index + 1}`);
              onDone();
            }}
          >
            {t('tour.skip')}
          </button>
        )}
      </div>
    </main>
  );
}
