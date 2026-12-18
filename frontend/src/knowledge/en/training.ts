import { chart, h, list, p, trainy } from '../blocks';
import type { ArticleText } from '../types';

export const TRAINING_EN: Record<string, ArticleText> = {
  frequency: {
    title: 'How many times a week',
    lead: 'What matters more is how many sets per muscle you do in a week than how many times you load it: with equal volume, frequency changes little.',
    applyLabel: 'Choose a program',
    body: [
      p(
        'A meta-analysis of 25 studies showed that with the same number of sets per week, training a muscle once, twice or three times is almost the same for growth.',
      ),
      p(
        '"Full body" and "split" (muscles by days) were compared as well. In 67 beginners over 8 weeks the result was the same, and a meta-analysis of 14 studies came to the same conclusion.',
      ),
      h('What to choose'),
      list(
        'You can twice a week: full body on two days.',
        'You can three times: full body on three days.',
        'You like to divide muscles by days: that works too, if you do not skip.',
      ),
      p('The best scheme is the one you will keep up for several months.'),
      trainy(
        'The catalog has programs for different numbers of days. Choose by how many times a week you can really go.',
      ),
    ],
  },
  'choosing-exercises': {
    title: 'How to choose exercises',
    lead: 'Choose exercises that are comfortable, safe and let you add load gradually, and stay with them for several weeks.',
    applyLabel: 'Open the exercise library',
    body: [
      h('What to look at'),
      list(
        'Cover the main groups: legs, back, chest, shoulders, arms.',
        'Compound exercises (squat, press, row) give a lot of work in little time.',
        'Add isolation exercises if some muscle needs more.',
        'Move without pain and in the full range you can control.',
        'Take what your gym has and what you like: an exercise you do beats an "ideal" one you skip.',
      ),
      h('There is no perfect exercise'),
      p(
        'According to reviews, muscle growth is generally the same with single-joint and multi-joint exercises and with different emphasis on lifting and lowering. What matters more is that you can raise the load gradually.',
      ),
      h('To change or not'),
      p(
        'A planned change of exercises over the course of a program may help. Frequent random rotation hurts: you do not see progress and start from zero every time.',
      ),
      trainy(
        'In the library you can search by muscle and equipment, and every exercise has a technique description. If it hurts or progress stalls, the app will offer a similar exercise.',
      ),
    ],
  },
  'weight-and-reps': {
    title: 'Weight and reps',
    lead: 'A wide range of weights works for muscle growth, as long as the set is truly hard. Strength grows better on heavy weights.',
    body: [
      p(
        'Meta-analyses compared light, medium and heavy weights with equal volume and sets close to failure. Muscle growth turned out the same, while strength grew better on heavy weights.',
      ),
      p(
        'The old scheme "5 reps for strength, 8–12 for mass, 15 and more for endurance" is not confirmed by research: a result is possible across a wide range.',
      ),
      h('Why 8–12 in Trainy'),
      p(
        "For most exercises this is a convenient range: hard enough, form does not suffer, and there is a clear goal: reach 12 and add weight. This is the app's choice for convenience, not a law of nature.",
      ),
      h('Reps and percent of maximum'),
      p(
        'How many reps a person can do at a given percent of their maximum depends little on sex, age and training status. But for the bench press and the leg press the numbers are different.',
      ),
      trainy(
        'The rep range is set in the program. When you reach the top of the range in all sets, the app suggests adding weight; if not, it keeps the weight and asks you to add reps.',
      ),
    ],
  },
  'how-many-sets': {
    title: 'How many sets',
    lead: 'For growth, people usually take 4 to 10 sets per muscle per week. The more, the higher the growth, but each next set adds less and less.',
    disagree:
      'An umbrella review of 14 meta-analyses advises at least 10 sets per muscle per week, while a review about training when time is short speaks of 4 or more. We give 4–10 as a guide: a beginner needs less, an experienced person may need more.',
    body: [
      chart('returns'),
      p(
        'A meta-regression of 67 studies shows that more sets give more growth, but the return diminishes. The first sets give the most, the tenth noticeably less.',
      ),
      h('What volume is'),
      p(
        'Volume is the work done in a week. The app shows it as two numbers: sets (how many working sets a muscle got) and kilograms (weight × reps over all working sets, for example 21,200 kg). Warm-ups do not count, dumbbells count as a pair.',
      ),
      p(
        'For growth the sets matter more: the meta-analyses count exactly them. Kilograms are handy for seeing progress: more kilograms with the same sets means you got stronger.',
      ),
      h('Where to start'),
      p(
        'A beginner needs little: two sets per exercise, which is about 4–6 sets per muscle per week. Add a set when progress slows and you manage to recover.',
      ),
      h('What to count'),
      p(
        'Sets are counted per muscle. The bench press works the chest, shoulders and triceps, so all three get part of the work.',
      ),
      p('"4–10" is a guide, not a norm. People recover differently.'),
      trainy('In "Progress" → "Week" you can see how many sets each muscle got.'),
    ],
  },
  rest: {
    title: 'How long to rest',
    lead: 'Between sets it is better to rest 2–3 minutes, closer to three for compound exercises. Resting too little is worse than resting a bit longer.',
    applyLabel: 'Set up rest',
    body: [
      p(
        'The shorter the rest, the more the reps drop in the following sets: the muscle has not recovered. A longer rest softens this drop.',
      ),
      h('You can go by your pulse'),
      p(
        'Start the next set when your pulse has almost returned to calm. According to the description of the study, this way the rest adapts to you rather than to the same number of seconds.',
      ),
      h('Supersets'),
      p(
        'Two exercises in a row save time, but fatigue and load are higher. Pairs for opposite muscles (chest and back) keep volume best. In a pair, a rest of 1 minute lowered total volume, 2–3 minutes was better.',
      ),
      trainy(
        'The rest timer starts after every set. The time for compound exercises, isolation exercises and after warm-up is changed in "Profile" → "Rest"; an exercise can have its own rest.',
      ),
    ],
  },
  progression: {
    title: 'Progression and the log',
    lead: 'Muscles grow when the load rises a little at a time. To see that, you need to log your sets.',
    body: [
      h('Double progression'),
      p(
        'First the reps grow inside the range, for example from 8 to 12. When you reach the top in all sets, you add weight and start the reps from the lower bound again.',
      ),
      p('Example: 3 × 10 at 40 kg, then 3 × 11, then 3 × 12, then 42.5 kg and 3 × 9.'),
      h('A new weight: two workouts to get used to it'),
      p(
        'After adding weight the reps go down: by the strength estimate, from 60 kg × 12 you get about 9–10 at 65 kg in the first set, and by the last one tiredness may leave 6–7. That is normal: a new weight takes one or two workouts to get used to.',
      ),
      list(
        'First workout with the new weight: up to two reps under the range to failure (6–7 for 8–12) is fine, the weight is not lowered.',
        'If it is even fewer, the other sets of the day are done with the former weight, and next workout the new one is tried again.',
        'Second workout: if the reps grew, you keep getting used to it. If not, you go back to the former weight, build up the reps and try again.',
        'Once every set reaches the bottom of the range, the new weight is your working weight: then you build the reps up to the top again.',
      ),
      h('If it does not grow'),
      p(
        'One session without progress is not a problem: sleep, stress and food matter. If there is no progress for several weeks, see the article "If progress does not grow".',
      ),
      h('Why a log'),
      p(
        'What is written is visible, what "seems" is not. Logging a set takes a couple of seconds, and in a month you will see real growth.',
      ),
      trainy(
        'When you reach the top of the range in all sets, the app suggests adding one step of weight. The "Why?" button explains each suggestion.',
      ),
    ],
  },
  'warm-up': {
    title: 'Warm-up',
    lead: 'For strength training a few light sets of the same exercise are usually enough. A long warm-up is not needed.',
    body: [
      p(
        'In a review of 31 studies, a warm-up with a sufficiently heavy weight improved strength and power. But whether it protects the upper body from injuries, no studies were found.',
      ),
      p(
        'In a small study, different kinds of warm-up did not change the number of reps to failure in the bench press, squat and biceps curl.',
      ),
      h('A typical scheme'),
      list(
        'First exercise of the day: two or three warm-up sets with rising weight and few reps.',
        'Next exercises for the same muscles: one light set is enough, or none at all.',
        'Warm-up sets should not tire you: you go up to the working weight without failure.',
      ),
      trainy(
        'A set can be marked as "warm-up": it does not go into records and suggestions. After a warm-up the rest timer can be shorter; this is set in "Profile" → "Rest".',
      ),
    ],
  },
  'short-on-time': {
    title: 'Short on time',
    lead: 'When time is short, keep the compound exercises and cut the sets: even a small dose gives a result.',
    body: [
      p(
        'A review about training when time is short advises: choose multi-joint exercises, remember that weekly volume matters more than frequency, and try to get 4 or more sets per muscle per week.',
      ),
      p(
        'Even one set a week raises strength more than no training. In a large data set (14,690 people), strength grew for years with one set to failure in six exercises once a week.',
      ),
      h('How to cut'),
      list(
        'Remove isolation exercises, keep the compound ones.',
        'Cut the number of sets, not the rest: short rest spoils sets more.',
        'A superset for opposite muscles saves time and keeps volume better.',
      ),
      trainy(
        'If you are short on time for a workout, the app can shorten the day: it first removes what affects growth least, and the main part stays. The program itself does not change.',
      ),
    ],
  },
  sleep: {
    title: 'Sleep and how you feel',
    lead: 'Lack of sleep makes a workout worse, and how you feel is a good signal: it is worth listening to.',
    body: [
      p(
        'A meta-analysis showed that lack of sleep worsens results in exercise. Morning sessions suffer noticeably less than evening ones.',
      ),
      p(
        'A review found that subjective ratings of how you feel reflect load more accurately than many objective measures.',
      ),
      h('What to do'),
      list(
        'Slept badly: keep the weight as it is and do not chase a record.',
        'No energy for several sessions in a row: give yourself an extra day or make the workout easier.',
        'If the tiredness drags on, it is better to see a doctor.',
      ),
      p('A bad day is not a failure: it cancels nothing.'),
      trainy(
        'When you mark "No energy" for several workouts in a row, the app advises you to rest or make the next workout easier.',
      ),
    ],
  },
  comeback: {
    title: 'A break and coming back',
    lead: 'After a break strength drops, but it comes back faster than it was gained the first time. Return gently.',
    body: [
      p(
        'A meta-analysis of 103 studies: stopping training lowers strength, and by how much depends on age, training status and duration.',
      ),
      p(
        'In a study of 55 people, after a 10-week break muscles and strength returned faster than they first grew. After 16 weeks of break the muscle fibres kept the nuclei gained in training: this is how the quick return of form is explained.',
      ),
      h('How to come back'),
      list(
        'Do not start from your old weights: the first sessions are light and with a reserve.',
        'If there was illness or injury, do not hurry to add: a doctor matters more than an app.',
      ),
      h('How not to lose form'),
      p(
        'Form can be maintained with a small dose. In young people a third or even a ninth of the usual load kept muscle growth.',
      ),
      trainy(
        'After a pause the app suggests starting lighter: about 5% from 21 days, 10% from 42 days, 15% from 90 days, 25% from 180 days. If the pause was because of illness or injury and lasted more than a week, the weight is not raised.',
      ),
    ],
  },
};
