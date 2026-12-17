import { chart, h, list, p, trainy } from '../blocks';
import type { ArticleText } from '../types';

export const START_EN: Record<string, ArticleText> = {
  'how-to-start': {
    title: 'How to start',
    lead: 'Two sessions a week of 20–30 minutes and two sets per exercise: that is enough to start growing.',
    applyLabel: 'Choose a program',
    body: [
      p(
        'You do not need to train "like the experienced people in the gym" right away. In the first weeks, the habit of showing up matters more than a perfect program.',
      ),
      h('A plan for the first weeks'),
      list(
        'Two sessions a week, with at least a day of rest between them.',
        'Each session covers the whole body: legs, back, chest, shoulders, arms. This format is called full body.',
        '5–7 exercises, two sets each. That is 20–30 minutes.',
        'Pick a weight that lets you finish a set with a couple of reps to spare. It is better to undershoot than to burn out.',
        'Log every set: after a couple of sessions the app starts to tell you when to add weight.',
      ),
      h('What to expect'),
      p(
        'Strength grows first, because the body is learning the movement. Visible changes in the muscles come later, and that is normal (more in the article "What you need to grow").',
      ),
      h('If you missed a session'),
      p(
        'Just come to the next one. The app does not scold you for a skip: it looks at what you did last time.',
      ),
      trainy(
        'The catalog has a "Full Body, 2 days" program: two whole-body sessions. You can take it with one tap in "Programs". It has three sets per exercise; at the start you can do two, and change the program to fit you later.',
      ),
    ],
    expert: [
      p(
        'Even one set a week raises strength more than no training. In a large data set (14,690 people), strength kept growing for years with one set to failure in six exercises once a week, fastest at the beginning. That is not the best plan, but it proves that "little" does not mean "pointless".',
      ),
      p(
        'With equal volume, "full body" and "split" (muscles by days) gave beginners the same result, so choose by your schedule.',
      ),
    ],
  },
  'what-you-need': {
    title: 'What you need to grow',
    lead: 'Muscles need three things: truly hard work, a gradual rise in load, and time to recover. The rest is detail.',
    body: [
      p(
        'Growth is not started by a special exercise or a clever scheme. It is started by ordinary work that is hard and unfamiliar for the muscle, repeated for weeks.',
      ),
      h('Three conditions'),
      list(
        'Truly hard: a set ends when a couple more reps with good form would no longer work.',
        'A little more each time: slightly more weight, reps or sets than before.',
        'Recovery: sleep, food and rest days between sessions.',
      ),
      h('What to expect'),
      p(
        "People grow very differently. In a study of 287 people, muscles grew on average by 4.8% over a training course, but for some by 30%, and for some slightly less than before. Strength grew by 21% on average. Do not compare yourself with other people's results.",
      ),
      p(
        'In the first 3–4 sessions the size of a muscle may grow a little from swelling after unfamiliar work: that is not growth yet. Real growth usually becomes visible after about 18 sessions. And strength grows earlier than the mirror changes.',
      ),
      trainy(
        'The app makes sure the load rises a little at a time: when you complete all the reps, it suggests adding weight. "Progress" shows whether your exercises are growing.',
      ),
    ],
    expert: [
      p(
        'The position stand of the American College of Sports Medicine (2026), based on 137 reviews: resistance training improves muscle strength and size. A network meta-analysis (2023) found that different schemes of sets and reps have a similar effect on muscle growth.',
      ),
    ],
  },
  'how-muscles-grow': {
    title: 'How muscles grow',
    lead: 'A session gives the muscle a signal, and the growth itself happens afterwards, on rest days: after training, muscles build protein for more than a day.',
    body: [
      p(
        'During a session the muscle does not grow, it receives a signal. The main signal is mechanical tension: the muscle works against a load that is heavy for it.',
      ),
      chart('protein'),
      p(
        'In the experiment one arm did the work. Muscle protein synthesis in it rose by 50% after 4 hours, by more than double after 24 hours, and almost returned to usual by 36 hours.',
      ),
      h('What this means for you'),
      list(
        'Rest days are part of training: that is when muscles are built.',
        'This does not mean a muscle must be loaded every day and a half: with equal volume, frequency hardly affects growth (see "How many times a week").',
      ),
      h('What else is named as a cause of growth'),
      p(
        'Scientists describe three signals: mechanical tension, small muscle damage and "the burn" (metabolic stress). The first is the main one. The others may add to it, but are not needed for growth on their own.',
      ),
      trainy(
        'That is why the app looks at weight and reps, not at "the burn" or soreness, and does not push you to train every day.',
      ),
    ],
    expert: [
      p(
        'At the cell level, as it grows, the strand inside a muscle fibre gets longer with new segments, and a whole strand can split lengthwise. This was seen in living heart cells, so as a picture of the mechanism it works, but as direct proof for skeletal muscle it does not.',
      ),
    ],
  },
};
