import { describe, expect, it } from 'vitest';
import { formatDuration, formatPace, formatTimedSet } from './format';
import { timedGoal } from './screens/programDraft';

describe('time and cardio formats', () => {
  it('says a duration in plain words', () => {
    expect(formatDuration(45)).toBe('45 с');
    expect(formatDuration(1200)).toBe('20 мин');
    expect(formatDuration(3900)).toBe('1 ч 5 мин');
  });

  it('computes the pace only with a distance', () => {
    expect(formatPace(1200, 3.5)).toBe('5:43 /км');
    expect(formatPace(1200, null)).toBeNull();
  });

  it('shows a cardio set with distance and pace, a time set only as time', () => {
    expect(formatTimedSet({ reps: 1200, distance_km: 3.5 }, 'cardio')).toContain('5:43 /км');
    expect(formatTimedSet({ reps: 60, distance_km: null }, 'time')).toBe('1 мин');
  });

  it('shows reps only and reps-or-time sets by what they were', () => {
    expect(formatTimedSet({ reps: 15 }, 'reps')).toBe('15 повт.');
    expect(formatTimedSet({ reps: 15, timed: false }, 'flex')).toBe('15 повт.');
    expect(formatTimedSet({ reps: 45, timed: true }, 'flex')).toBe('45 с');
  });

  it('makes a goal of one set', () => {
    expect(timedGoal(600)).toEqual({
      scheme: 'straight',
      sets: '1',
      reps_low: '600',
      reps_high: '600',
    });
  });
});
