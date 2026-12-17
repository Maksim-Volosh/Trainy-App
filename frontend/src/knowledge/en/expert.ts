import { h, list, p, trainy } from '../blocks';
import type { ArticleText } from '../types';

export const EXPERT_EN: Record<string, ArticleText> = {
  plateau: {
    title: 'Plateau',
    lead: 'A plateau is when there has been no progress in an exercise for 12 weeks (84 days) or more. For less than that the app says "holding".',
    body: [
      h('The statuses'),
      list(
        'Growing: the typical result of the latest workouts is clearly above the earlier best, by 5.5–8%. The more workouts, the smaller the difference needed.',
        'Growing slowly: higher, but by less than that, 2.5–4%.',
        'Holding: about the same result, within 3%, for less than 12 weeks.',
        'Plateau: the same result for 12 weeks or more.',
        'Declining: the typical result fell by 5.5–8% against the previous workouts.',
        'Little data: at least 6 workouts with the exercise are needed.',
      ),
      p(
        'The typical result is the middle of the best sets of several workouts in a row, so one good or bad day hardly changes the status.',
      ),
      h('How much data is needed'),
      p(
        'The status appears after 6 workouts with the exercise: the last three are compared with the three before them. The more history, the larger the window, up to 6 against 6.',
      ),
      p(
        'After a break in training of 4 weeks or more the history is counted anew, and a plateau comes after 6 weeks instead of 12.',
      ),
      p('What to do while progress does not grow is in the article "If progress does not grow".'),
    ],
  },
  stalled: {
    title: 'If progress does not grow',
    lead: 'If an exercise is holding, on a plateau or going down, first check sleep and food, then add work, and change the exercise last.',
    body: [
      h('Order of actions'),
      list(
        'Check the basics: sleep, food, stress, whether something hurts.',
        'Add a set for that muscle: a little more work often moves progress.',
        'If that did not help, replace the exercise with a similar one for the same muscles.',
      ),
      p(
        'Replacement goes last, because frequent random changes of exercises hurt, while a planned one may help. Give the current one a chance first.',
      ),
      trainy(
        'In the "Why?" window the "What to do" block offers "Add a set" (if there has been no progress for over 4 weeks) or "Replace with a similar one" (over 12 weeks). You can change it only for today or in the program. If you train unevenly, the first advice is to train more evenly.',
      ),
    ],
  },
  periodization: {
    title: 'Periodization and deload',
    lead: 'For muscle growth, complicated schemes with "waves" of load are not needed. An easy week sometimes helps how you feel and your strength.',
    body: [
      p(
        'Linear and undulating periodization were compared in 13 studies: they affect muscle growth equally. With equal volume, periodization affects strength in trained people better, but not growth.',
      ),
      h('A deload week'),
      p(
        'In 39 trained people a week without training in the middle of 9 weeks did not affect muscle growth, but strength grew less than without it. In untrained men, weeks with lower volume gave the same growth as constant load.',
      ),
      h('When it is needed'),
      list(
        'tiredness piles up and there is no energy for sessions;',
        'there has been no progress for several weeks, while sleep and food are fine;',
        'after a very hard period.',
      ),
      p('A deload is a week with fewer sets and lighter weight, not a vacation.'),
      trainy(
        'The app does not build "waves" of load itself. You can do a deload yourself: for a week do fewer sets and take a lighter weight.',
      ),
    ],
  },
  'estimated-max': {
    title: 'Estimated max',
    lead: 'The estimated max is an estimate of the weight you could lift once. It is calculated from a set, and it is only a guide.',
    body: [
      p(
        'Formulas calculate the maximum from weight and number of reps. The fewer reps in the set, the more accurate: an estimate from 5 reps is more accurate than from 10 or 20.',
      ),
      p(
        'The accuracy of formulas differs between people, so look at the trend, not at a particular number. A real max test gives close results when repeated, but it is hard and risky, and usually not needed.',
      ),
      p(
        'The number of reps at a percent of maximum depends little on sex, age and training status, but for the bench press and the leg press it is different.',
      ),
      trainy(
        'The app calculates the estimated max only from sets of up to 12 reps. A rise of this number is the basis for records.',
      ),
    ],
  },
};
