import type { Workout } from '../api/client';
import { formatTimedSet, formatWeight } from '../format';
import { t } from '../i18n';
import { Icon } from '../icons';
import { NoteMark } from '../NoteMark';
import { RecordMark } from '../RecordMark';
import { beatLast, beatText, lastFull } from './beatLast';
import { typeMark } from './SetRow';
import { verdictLines } from './verdict';

/** What was done in a finished workout: every set is a row, the praise closes the exercise. */
export function DoneExercises({
  items,
  light = false,
}: {
  items: Workout['exercises'];
  /** A workout of a light week is not compared with the usual ones. */
  light?: boolean;
}) {
  return (
    <div className="done-list">
      {items.map((item) => {
        // With even targets the verdict closes the exercise: one line, never two that argue.
        const judged = item.verdict ? verdictLines(item.verdict) : null;
        const beat =
          light || item.suggestion?.targets
            ? null
            : beatLast(item.sets, lastFull(item.recent)?.sets);
        return (
          <section key={item.id}>
            <h3>{item.name}</h3>
            <ul className="done-sets">
              {item.sets.map((set, index) => {
                // A set to failure is named so; a warm-up is not asked about the reserve.
                const failure = set.type === 'failure';
                const left = failure ? null : set.reps_in_reserve;
                return (
                  <li key={set.id}>
                    <span className="set-type done">{typeMark(set.type, index + 1)}</span>
                    <span>
                      {item.record_type === 'weighted'
                        ? `${formatWeight(set.weight)} × ${set.reps}`
                        : formatTimedSet(set, item.record_type)}
                      {failure && <small>{t('set.failure')}</small>}
                      {left !== null && (
                        <small>
                          {t('workout.reserve')} {left === 4 ? '4+' : left}
                        </small>
                      )}
                    </span>
                    {set.note && <NoteMark note={set.note} />}
                    {set.record && <RecordMark record={set.record} set={set} />}
                  </li>
                );
              })}
            </ul>
            {judged && (
              <p className={judged.praise ? 'beat praise' : 'hint'}>
                {judged.praise && <Icon name="up" />}
                <span>{judged.text}</span>
              </p>
            )}
            {beat && (
              <p className="beat praise">
                <Icon name="up" />
                <span>{beatText(beat)}</span>
              </p>
            )}
          </section>
        );
      })}
    </div>
  );
}
