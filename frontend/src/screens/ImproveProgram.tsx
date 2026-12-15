/** What the program gives in a week and what could be better: a verdict in words and a few cards. */
import { useCallback, useEffect, useState } from 'react';

import {
  getCoachSettings,
  getProgramAnalysis,
  saveCoachSettings,
  type CoachSettings,
  type ExerciseSummary,
  type Finding,
  type MuscleGroup,
  type Program,
} from '../api/client';
import { LoadError, Skeleton } from '../components';
import { formatNumber } from '../format';
import { t, type TranslationKey } from '../i18n';
import { useLoad } from '../useLoad';
import { AccentChips } from './Accents';
import { ImproveGaps } from './ImproveGaps';

// The most important first.
const ORDER = [
  'missing',
  'low',
  'push_pull',
  'upper_lower',
  'hips_knees',
  'frequency',
  'high',
  'time',
];

const round = (value: number | null) => formatNumber(Math.round((value ?? 0) * 10) / 10);

export function describe(finding: Finding): { title: string; sub: string } {
  const params = {
    muscle: finding.muscle ? t(`muscle.${finding.muscle}`) : '',
    value: round(finding.value),
    norm: round(finding.norm),
    day: finding.day ?? '',
  };
  const kind = finding.kind;
  const title =
    kind === 'push_pull'
      ? t(finding.lacking === 'push' ? 'improve.push_pull.push' : 'improve.push_pull.pull')
      : t(`improve.${kind}` as TranslationKey, params);
  return { title, sub: t(`improve.${kind}.sub` as TranslationKey, params) };
}

export function ImproveProgram({
  id,
  version,
  onPick,
  onCreated,
}: {
  id: number;
  version: number;
  onPick: (picked: (exercise: ExerciseSummary) => void) => void;
  onCreated: (program: Program) => void;
}) {
  const load = useCallback(() => getProgramAnalysis(id), [id]);
  const { data, error, reload } = useLoad(load);
  const [coach, setCoach] = useState<CoachSettings | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    getCoachSettings().then(setCoach, () => setCoach(null));
  }, []);

  // A different priority changes the norms of its muscles, so the analysis is read again.
  const choose = (accents: MuscleGroup[]) => {
    if (!coach) return;
    const next = { ...coach, accents };
    setCoach(next);
    saveCoachSettings(next).then(
      () => {
        setFailed(false);
        reload();
      },
      () => setFailed(true),
    );
  };

  if (error !== undefined) return <LoadError onRetry={reload} />;
  if (!data) return <Skeleton />;
  const findings = [...data.findings].sort((a, b) => ORDER.indexOf(a.kind) - ORDER.indexOf(b.kind));
  return (
    <>
      <h1>{t('improve.title')}</h1>
      <section className="card">
        <h2>{t(`improve.verdict.${data.verdict}` as TranslationKey)}</h2>
        <p className="hint">{t(`improve.verdict.${data.verdict}.sub` as TranslationKey)}</p>
      </section>
      {findings.length === 0 ? (
        <p className="hint">{t('improve.nothing')}</p>
      ) : (
        <ul className="list stack">
          {findings.map((finding, index) => {
            const { title, sub } = describe(finding);
            return (
              <li
                key={`${finding.kind}-${finding.muscle ?? finding.day ?? index}`}
                className="card"
              >
                <strong>{title}</strong>
                <small className="hint">{sub}</small>
              </li>
            );
          })}
        </ul>
      )}
      <ImproveGaps id={id} version={version} onPick={onPick} onCreated={onCreated} />
      {coach && (
        <section className="card">
          <h2>{t('accents.question')}</h2>
          <AccentChips value={coach.accents} onChange={choose} />
          <p className="hint">{t('accents.hint')}</p>
          {failed && <p className="error">{t('notSaved')}</p>}
        </section>
      )}
      <p className="hint">{t('mus.normsHelp')}</p>
    </>
  );
}
