import { h, list, p, trainy } from '../blocks';
import type { ArticleText } from '../types';

export const EXPERT_EN: Record<string, ArticleText> = {
  plateau: {
    title: 'Plateau',
    lead: 'A plateau is when there has been no progress in an exercise for 12 weeks (84 days) or more. For less than that the app says "holding".',
    body: [
      h('The statuses'),
      list(
        'Growing: the usual result of the latest workouts is clearly above the earlier best, by 5.5–8%. The more workouts, the smaller the difference needed.',
        'Growing slowly: higher, but by less than that, 2.5–4%.',
        'Holding: about the same result, within 3%, for less than 12 weeks.',
        'Plateau: the same result for 12 weeks or more.',
        'Declining: the usual result fell by 5.5–8% against the previous workouts.',
        'Little data: at least 6 workouts with the exercise are needed.',
      ),
      p(
        'The usual result is the middle of the best sets of several workouts in a row, so one good or bad day hardly changes the status.',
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
    title: 'Periodization and the light week',
    lead: 'Periodization is a plan where the load changes: now heavier, now lighter. Muscle growth does not need complicated schemes, and a light week is a way to rest without quitting.',
    body: [
      h('What studies show'),
      list(
        'Muscles: with the same total work, a plan with changing load and a plain one give the same growth (a review of 35 studies).',
        'One-rep strength: it grows slightly better with changing load.',
        'The type of scheme: load rising from month to month or changing from workout to workout makes no difference for muscle growth (a review of 13 studies).',
      ),
      h('What a light week is'),
      p(
        'It is also called a deload. You go to the same workouts and do the same exercises, but with less weight, fewer sets and no set to failure. It is not skipping: the habit of going stays.',
      ),
      h('Does it help'),
      p(
        'Honestly: there are few direct studies, and they have not proved that you grow faster after a light week. But they show that it does not spoil muscle growth.',
      ),
      list(
        '19 beginners trained one arm and one leg as usual for 8 weeks, and gave the others much less work in weeks 4 and 8. Muscles and the 10-rep weight grew the same.',
        '39 trained people: half of them did not train at all for a week in the middle of 9 weeks. Muscles grew the same, but leg strength grew less than in those who did not stop.',
      ),
      p(
        'That is why our light week is not a week on the couch: the weight drops a little and you keep training. A week exactly like ours has not been tested directly.',
      ),
      h('What experienced people do'),
      p(
        '246 strength and physique athletes were surveyed. All of them take light weeks, on average every 5–6 weeks and for about 6 days. The main reason is to manage tiredness. This is a habit of experienced people, not proof that it works.',
      ),
      h('When to turn it on'),
      list(
        'tiredness piles up and the usual weights feel heavier;',
        'muscles take long to recover after workouts;',
        'several weeks in a row were hard, in training or in life;',
        'the week ahead will be difficult and you do not want to skip.',
      ),
      p(
        'If these are your first months or you often skip, a light week is usually not needed: you already get enough rest. If something hurts, it is not a treatment: mark the pain on the exercise, and if it does not pass, see a doctor.',
      ),
      h('How to turn it on in Trainy'),
      p(
        'On "Today", next to the workout time, there is a "Normal week" button. Press it and choose "From today" (until Sunday) or "From Monday" (the whole next week). You can end it early in the same place. On Monday the week becomes normal by itself.',
      ),
      trainy(
        'In a light week the app lowers the weight by about 10%, or by one step if the weight step is big. There is one set less: 3 instead of 4, 2 instead of 3, while 2 and 1 stay. The warm-up is one set, the reps are the same. Example: a press of 60 kg for 3 sets becomes 55 kg for 2 sets. Shortening by time works here too.',
      ),
      h('When the app offers it'),
      p(
        'If you had at least two workouts a week for six weeks in a row and no light week among them, a card on "Today" offers to start one on Monday. Answer "Not now" and the app will not ask for two weeks. Beginners are not offered it in their first three months. It never turns itself on: you decide.',
      ),
      h('What happens to your progress'),
      p(
        'Light workouts stay in your history with a mark, and on the graph they are empty circles. They do not count as a decline, a plateau or a break. After a light week the weight goes back to what it was, and if you had earned an increase before it, you keep it.',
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
