import { easeWorkoutExercise, nameRemovedReason, type Hardship, type Workout } from '../api/client';
import { Chips } from '../components';
import { t } from '../i18n';
import { hardshipName } from './Hardship';

const REASONS: Hardship[] = ['no_energy', 'sick', 'no_time', 'discomfort'];

type Item = Workout['exercises'][number];

const working = (item: Item) => item.sets.filter((s) => s.type !== 'warmup').length;

/** What was planned but not done: left out, or not even started. */
export function skippedOf(workout: Workout) {
  const untouched = workout.exercises.filter((item) => item.sets.length === 0);
  return { removed: workout.removed, untouched };
}

/** The list «Пропущено», with the reason where it is known. */
export function SkippedList({ workout }: { workout: Workout }) {
  const { removed, untouched } = skippedOf(workout);
  if (removed.length + untouched.length === 0) return null;
  return (
    <>
      <h2 className="label">{t('summary.skipped')}</h2>
      <ul className="group">
        {removed.map((item) => (
          <li key={item.exercise_id} className="summary-row">
            <strong>{item.name}</strong>
            {item.reason && <small>{hardshipName(item.reason)}</small>}
          </li>
        ))}
        {untouched.map((item) => (
          <li key={`u${item.id}`} className="summary-row">
            <strong>{item.name}</strong>
            {item.hardship && <small>{hardshipName(item.hardship)}</small>}
          </li>
        ))}
      </ul>
    </>
  );
}

/** One question at a time: why the first skipped exercise was skipped, then the next. */
export function WhySkipped(props: { id: number; workout: Workout; onAnswered: () => void }) {
  const { id, workout } = props;
  const gone = workout.removed.find((item) => item.reason === null);
  const untouched = workout.exercises.find((item) => item.sets.length === 0 && !item.hardship);
  const short = workout.exercises.find(
    (item) =>
      // Without weight there is no plan of sets to fall short of.
      item.record_type === 'weighted' &&
      item.hardship === null &&
      item.plan !== null &&
      working(item) < item.plan.sets,
  );

  let name: string;
  let key: 'summary.whySkipped' | 'summary.hindered';
  let answer: (reason: Hardship) => Promise<unknown>;
  if (gone) {
    name = gone.name;
    key = 'summary.whySkipped';
    answer = (reason) => nameRemovedReason(id, gone.exercise_id, reason);
  } else if (untouched) {
    name = untouched.name;
    key = 'summary.whySkipped';
    answer = (reason) => easeWorkoutExercise(id, untouched.id, reason);
  } else if (short) {
    name = short.name;
    key = 'summary.hindered';
    answer = (reason) => easeWorkoutExercise(id, short.id, reason);
  } else {
    return null;
  }

  const question = t(key, { name });
  return (
    <div className="card">
      <p>{question}</p>
      <Chips
        name={question}
        values={REASONS}
        selected={null}
        label={hardshipName}
        onSelect={(value) => void answer(value).then(props.onAnswered)}
      />
      <small>{t('summary.hinderedHint')}</small>
    </div>
  );
}
