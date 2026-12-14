import { BenchPress } from './BenchPress';

const ANIMATIONS: Record<string, () => React.JSX.Element> = {
  'bench-press': BenchPress,
};

/** Whether the exercise has its own animation instead of the photos. */
export const hasAnimation = (slug: string | null): boolean => slug !== null && slug in ANIMATIONS;

export function ExerciseAnimation({ slug }: { slug: string | null }) {
  const Animation = slug === null ? undefined : ANIMATIONS[slug];
  return Animation ? (
    <div className="animation-frame">
      <Animation />
    </div>
  ) : null;
}
