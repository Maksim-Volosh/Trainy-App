import { chart, h, list, p, terms, trainy } from '../blocks';
import type { ArticleText } from '../types';

export const BASICS_EN: Record<string, ArticleText> = {
  myths: {
    title: 'Myths about training',
    lead: 'The burn, "shocking" workouts and a hormone spike after a session are not what growth rests on.',
    body: [
      h('"The burn means the muscles are growing"'),
      p(
        'The burn is a trace of metabolic stress. It may add to growth, but the main signal is mechanical tension: the muscle finds it hard. There is no need to chase the burn.',
      ),
      h('"You need a hormone spike after training"'),
      p(
        'Reviews find no direct link between muscle growth and short-lived spikes of testosterone and growth hormone after a session. Hormones matter, but through the general background, not through "bursts".',
      ),
      h('"You must shock your muscles by changing exercises"'),
      p(
        'A planned, thoughtful change of exercises may help, while frequent random rotation hurts. If there is no reason (pain, plateau), stay with the same movements: that way you can see progress.',
      ),
      h('"You must feel the muscle"'),
      p(
        'In a small study, how a person rated the work of a muscle did not match its real activity on sensors. Feeling is not proof. Go by what is written down: weight and reps.',
      ),
      h('"There is a best exercise"'),
      p(
        'According to reviews, muscle growth is generally the same with single-joint and multi-joint exercises, and with lifting and lowering emphasis. There is no magic exercise: choose the one that is comfortable, safe and lets you add load.',
      ),
      trainy(
        'Trainy does not chase the burn and does not require constant changes of exercises: it looks at weight and reps and tells you when to add.',
      ),
    ],
  },
  'soreness-and-pain': {
    title: 'Soreness and pain are different',
    lead: 'Soreness is not a sign of a good workout. And sharp pain, or pain in a joint, is not soreness: it is a signal to stop.',
    body: [
      h('Soreness'),
      p(
        'A dull, pulling ache in the muscle itself a day or two after unfamiliar work. Its absence does not mean the workout was wasted. In a study, a group without muscle damage gained as much as a group with damage and pain, and according to reviews, damage does not cause growth or increase it.',
      ),
      p(
        'If soreness stops you from doing the movement correctly, it is better to give the muscle a day.',
      ),
      h('Pain'),
      p('Signs that this is not soreness:'),
      list(
        'sharp, stabbing, "shooting";',
        'in a joint or tendon, not in the middle of the muscle;',
        'grows during the set itself;',
        'does not go away for several days and gets in the way of walking or sleeping.',
      ),
      p(
        'In that case do not push through: stop the set, replace the exercise or skip it. If the pain is severe or unusual, see a doctor. The app does not diagnose and does not advise training through pain.',
      ),
      trainy(
        'In any exercise you can mark what hurts. The app will offer to replace the exercise, make it easier or skip it, and at the next workout it will remind you that it was unpleasant there.',
      ),
    ],
  },
  failure: {
    title: 'What failure is',
    lead: 'Failure is the rep after which the next one with proper form would not work. It is worth getting close to it, but not worth taking every set to it.',
    disagree:
      'Other reviews show that with equal volume, taking sets to failure is not necessary. We advise getting close to it, but we do not require it.',
    body: [
      h('Technical failure'),
      p(
        'This is not the moment when the muscles "switched off". It is the moment when form begins to fall apart: you swing, help with your body, shorten the range. The last rep with good form is your failure. The next one is already "dirty": do not count it.',
      ),
      h('Reserve'),
      p('Reserve is how many more reps you could still do with good form.'),
      list(
        '0: failure, could not do more.',
        '1–2: hard, but a little is left.',
        '4 or more: it was easy.',
      ),
      p(
        'A set that you stopped with a reserve of 5 or more is too light for the muscle. A good guide for working sets: a reserve of 0–2.',
      ),
      h('Why the reps get fewer'),
      chart('fatigue'),
      p(
        "If you take the same weight and do every set close to failure, the second set will have about 70% of the first one's reps, then about 55%, 50%, 45%. A longer rest softens the drop. This is normal and does not mean you are getting weaker.",
      ),
      trainy(
        'In the "During a workout" settings you can turn on the "Could do more" mark: the app will take the reserve into account when it suggests weight. If all sets reached the top of the range and each was at failure, it may suggest repeating that weight once more to lock it in.',
      ),
    ],
    expert: [
      p(
        'The drop in reps of 100/70/55/50/45/45% comes from 29 studies of sets to failure with the same weight. The author of the analysis asks to use these numbers as a guide, with caution.',
      ),
    ],
  },
  glossary: {
    title: 'Glossary',
    lead: 'Short explanations of words you meet in the app.',
    body: [
      terms(
        ['Rep', 'One full movement: lower the weight and lift it.'],
        ['Set', 'Several reps in a row without stopping.'],
        ['Working weight', 'The weight you use for the main sets of an exercise.'],
        [
          'Warm-up set',
          'A light set before the working ones. It does not go into records or suggestions.',
        ],
        ['Volume', 'How much work you did: usually counted as sets per muscle per week.'],
        ['Reserve', 'How many reps you could do beyond the logged ones.'],
        ['Failure', 'A set after which one more rep with good form would not work.'],
        ['Compound exercise', 'Works several muscles and joints at once: squat, press, row.'],
        ['Isolation exercise', 'Loads mainly one muscle: biceps curl, lateral raise.'],
        ['Full body', 'A session for the whole body, every time.'],
        [
          'Split',
          'Muscles are divided between days: for example upper and lower, or chest and back apart.',
        ],
        ['Superset', 'Two exercises in a row with no rest between them.'],
        ['Drop set', 'A set where after failure the weight is lowered and you continue.'],
        ['Progression', 'A gradual rise of load: weight, reps or sets.'],
        ['Plateau', 'Several sessions in a row with no growth in an exercise.'],
        [
          'Estimated max',
          'An estimate of the weight you could lift once, from a set of several reps.',
        ],
        ['Soreness', 'A pulling ache in the muscle a day or two after unfamiliar work.'],
      ),
    ],
  },
};
