/** A picture for a Telegram story, drawn on a canvas in the look of the app. */
import { createShare, type Workout } from './api/client';
import { formatDate, formatNumber, formatWeight, weightText } from './format';
import logoUrl from './assets/logo.svg';
import { toDisplay } from './units';
import { t } from './i18n';

const W = 1080;
const H = 1920;
// Telegram covers the top and the bottom of a story with its own buttons.
const SAFE_TOP = 300;
const SAFE_BOTTOM = 1620;
const SIDE = 96;
const BOT = '@app_trainy_bot';

export type Card =
  | { kind: 'record'; exercise: string; weight: number; reps: number; day: string }
  | {
      kind: 'workout';
      day: string;
      minutes: number | null;
      exercises: number;
      sets: number;
      volume: number;
      records: { name: string; result: string }[];
    }
  // A week or a month: the figures are ready-made text, the rows are the list under them.
  | {
      kind: 'period';
      label: string;
      title: string;
      /** The small title above the rows. */
      heading: string;
      stats: [string, string][];
      rows: { name: string; result: string }[];
    };

const token = (name: string) =>
  getComputedStyle(document.documentElement).getPropertyValue(name).trim();
const DISPLAY = "'Sofia Sans Condensed Variable', 'Inter Variable', sans-serif";
const TEXT = "'Inter Variable', system-ui, sans-serif";

function lines(c: CanvasRenderingContext2D, text: string, width: number, max: number): string[] {
  const out: string[] = [];
  let line = '';
  for (const word of text.split(' ')) {
    const next = line ? `${line} ${word}` : word;
    if (line && c.measureText(next).width > width) {
      out.push(line);
      line = word;
    } else line = next;
  }
  out.push(line);
  if (out.length > max) {
    out.length = max;
    out[max - 1] = `${out[max - 1].replace(/\s*\S*$/, '')}…`;
  }
  return out;
}

function pill(
  c: CanvasRenderingContext2D,
  text: string,
  x: number,
  y: number,
  fill: string,
  ink: string,
) {
  c.font = `700 40px ${TEXT}`;
  const width = c.measureText(text).width + 64;
  c.fillStyle = fill;
  c.beginPath();
  c.roundRect(x, y, width, 84, 42);
  c.fill();
  c.fillStyle = ink;
  c.textBaseline = 'middle';
  c.fillText(text, x + 32, y + 44);
  c.textBaseline = 'alphabetic';
}

export async function drawCard(card: Card): Promise<HTMLCanvasElement> {
  await Promise.all([
    document.fonts.load(`700 120px ${DISPLAY}`),
    document.fonts.load(`600 40px ${TEXT}`),
    document.fonts.load(`400 40px ${TEXT}`),
  ]);
  const canvas = document.createElement('canvas');
  canvas.width = W;
  canvas.height = H;
  const c = canvas.getContext('2d')!;
  const accent = token('--accent') || '#6cc4ff';
  const ink = token('--accent-text') || '#1a0f06';
  const text = token('--text') || '#f6f1e8';
  const hint = token('--hint') || '#a39b8e';
  const line = token('--line-strong') || '#443e37';

  c.fillStyle = token('--bg') || '#0d0c0b';
  c.fillRect(0, 0, W, H);
  const glow = c.createRadialGradient(W / 2, 760, 40, W / 2, 760, 900);
  glow.addColorStop(0, `${accent}40`);
  glow.addColorStop(1, `${accent}00`);
  c.fillStyle = glow;
  c.fillRect(0, 0, W, H);

  // The mark of the app before the name, a little under the middle of the letters to look level;
  // the glyph fills the middle of its 1024 square.
  let shift = 0;
  try {
    const logo = new Image();
    logo.src = logoUrl;
    await logo.decode();
    c.drawImage(logo, 190, 235, 640, 550, SIDE, SAFE_TOP - 46, 65, 56);
    shift = 65 + 28;
  } catch {
    // The card is fine without the mark.
  }
  c.fillStyle = text;
  c.font = `800 64px ${DISPLAY}`;
  c.letterSpacing = '14px';
  c.fillText('TRAINY', SIDE + shift, SAFE_TOP);
  c.letterSpacing = '0px';

  if (card.kind === 'record') {
    pill(c, t('share.record'), SIDE, SAFE_TOP + 90, accent, ink);
    c.fillStyle = text;
    c.font = `800 112px ${DISPLAY}`;
    const name = lines(c, card.exercise.toUpperCase(), W - SIDE * 2, 3);
    name.forEach((row, i) => c.fillText(row, SIDE, SAFE_TOP + 330 + i * 120));
    const y = SAFE_TOP + 330 + name.length * 120 + 170;
    c.fillStyle = accent;
    c.font = `800 330px ${DISPLAY}`;
    c.fillText(weightText(card.weight), SIDE, y);
    const figure = c.measureText(weightText(card.weight)).width;
    c.fillStyle = text;
    c.font = `700 96px ${DISPLAY}`;
    c.fillText(t('share.kg'), SIDE + figure + 28, y);
    c.fillStyle = hint;
    c.font = `600 64px ${TEXT}`;
    c.fillText(t('share.reps', { count: `${card.reps}` }), SIDE, y + 110);
    c.font = `400 44px ${TEXT}`;
    c.fillText(formatDate(card.day), SIDE, y + 190);
  } else {
    const workout = card.kind === 'workout';
    pill(c, workout ? t('share.workout') : card.label, SIDE, SAFE_TOP + 90, accent, ink);
    c.fillStyle = text;
    c.font = `800 112px ${DISPLAY}`;
    c.fillText((workout ? formatDate(card.day) : card.title).toUpperCase(), SIDE, SAFE_TOP + 330);
    const stats: [string, string][] = workout
      ? [
          ...(card.minutes === null
            ? []
            : [[`${card.minutes}`, t('done.minutes')] as [string, string]]),
          [`${card.exercises}`, t('done.exercises')],
          [`${card.sets}`, t('done.sets')],
          [formatNumber(Math.round(toDisplay(card.volume))), t('share.volumeKg')],
        ]
      : card.stats;
    const rows = workout ? card.records : card.rows;
    const col = (W - SIDE * 2) / 2;
    stats.forEach(([figure, label], i) => {
      const x = SIDE + (i % 2) * col;
      const y = SAFE_TOP + 540 + Math.floor(i / 2) * 270;
      c.fillStyle = accent;
      let size = 190;
      c.font = `800 ${size}px ${DISPLAY}`;
      // A long figure shrinks to its own column instead of running into the next one.
      while (c.measureText(figure).width > col - 32 && size > 100) {
        size -= 10;
        c.font = `800 ${size}px ${DISPLAY}`;
      }
      c.fillText(figure, x, y);
      c.fillStyle = hint;
      c.font = `600 44px ${TEXT}`;
      c.fillText(label, x, y + 64);
    });
    c.strokeStyle = line;
    c.lineWidth = 2;
    const top = SAFE_TOP + 540 + Math.ceil(stats.length / 2) * 270 - 60;
    if (rows.length > 0 && top + 130 < SAFE_BOTTOM) {
      c.beginPath();
      c.moveTo(SIDE, top);
      c.lineTo(W - SIDE, top);
      c.stroke();
      c.fillStyle = hint;
      c.font = `700 32px ${TEXT}`;
      c.letterSpacing = '4px';
      c.fillText((workout ? t('summary.records') : card.heading).toUpperCase(), SIDE, top + 62);
      c.letterSpacing = '0px';
      rows.slice(0, workout ? 3 : 4).forEach((record, i) => {
        const y = top + 130 + i * 84;
        if (y > SAFE_BOTTOM - 40) return;
        c.fillStyle = text;
        c.font = `600 40px ${TEXT}`;
        const result = c.measureText(record.result).width;
        const room = W - SIDE * 2 - result - 40;
        let name = record.name;
        while (name.length > 1 && c.measureText(name).width > room) name = `${name.slice(0, -2)}…`;
        c.fillText(name, SIDE, y);
        c.fillStyle = accent;
        c.textAlign = 'right';
        c.fillText(record.result, W - SIDE, y);
        c.textAlign = 'left';
      });
    }
  }

  c.fillStyle = hint;
  c.font = `600 48px ${TEXT}`;
  c.fillText(BOT, SIDE, SAFE_BOTTOM + 60);
  return canvas;
}

/** Opens the story editor of Telegram with the card; false when this Telegram cannot. */
export async function shareCard(card: Card): Promise<boolean> {
  const app = window.Telegram?.WebApp;
  if (!app?.initData || !app.isVersionAtLeast('7.8')) return false;
  const canvas = await drawCard(card);
  const image = canvas.toDataURL('image/png').split(',')[1];
  const { path } = await createShare(image);
  app.shareToStory(`${window.location.origin}${path}`, { text: t('share.caption') });
  return true;
}

/** The card of a finished workout, the same wherever it is shared from. */
export function workoutCard(workout: Workout): Card {
  const exercises = workout.exercises.filter((item) => item.sets.length > 0);
  const minutes =
    workout.started_at && workout.finished_at
      ? Math.round((Date.parse(workout.finished_at) - Date.parse(workout.started_at)) / 60000)
      : null;
  return {
    kind: 'workout',
    day: workout.performed_on,
    minutes,
    exercises: exercises.length,
    sets: exercises.reduce((total, item) => total + item.sets.length, 0),
    volume: exercises.reduce(
      (total, item) =>
        total +
        item.sets.reduce(
          (sum, set) => (set.type === 'warmup' ? sum : sum + Math.max(set.weight, 0) * set.reps),
          0,
        ),
      0,
    ),
    records: exercises.flatMap((item) =>
      item.sets.flatMap((set) =>
        set.record
          ? [{ name: item.name, result: `${formatWeight(set.weight)} × ${set.reps}` }]
          : [],
      ),
    ),
  };
}
