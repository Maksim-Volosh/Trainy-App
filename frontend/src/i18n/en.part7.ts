import type { TranslationKey } from './index';

/** Even targets and the verdict. */
export const enPart7: Partial<Record<TranslationKey, string>> = {
  'even.from': 'from {reps}',
  'even.grow':
    'Today {targets}. Do not empty yourself on the first set, so there is enough for the rest.',
  'even.aim': 'Today {targets}.',
  'even.lastOpen': 'The last set: as many as you can, up to {high}.',
  'even.lowered':
    'The last two workouts came out lower than usual — it happens. The goal is nearer today: {targets}. Do not empty yourself on the first set.',
  'even.filled':
    'Today {targets}. Last time there were fewer sets than planned ({sets}): the missing ones are counted as the last one.',
  'even.missed_once':
    'Last time one set was under {low}. It happens: sleep, food, the day. Same goal: {targets}.',
  'even.limit':
    'All done, but every set was at your limit. Once more at this weight: {targets}, the first sets not to failure.',
  'even.new':
    'Every set reached {top}, so {weight}. At least {low} in each set, the first ones not to failure. The last one: as many as you can, up to {high}. The first workout or two may come out under {low}, that is normal.',
  'even.newOther':
    'At least {low} in each set, the first ones not to failure, the last one as many as you can, up to {high}.',
  'even.more_reps':
    'Every set reached {base}. The step of {step} {unit} is big here, so today {targets} — we go on to {high}. Or take {next} with the button below.',
  'even.bigStep':
    'Today {targets}. The weight step is big here, so we go up to {high}; once every set reaches {base} you can take {next} with a button.',
  'even.hold_pain':
    'This one felt wrong, so no goal to grow today: {targets}, the last set not to failure either. Do not push through pain.',
  'even.hold_sick':
    'You were ill lately, so no goal to grow today: {targets}, not to failure. If you had a fever or trouble breathing, ask a doctor first.',
  'even.hold_injury': 'No hurry after an injury: {targets}, not to failure.',
  'even.hold_readiness':
    'Feeling so-so — we hold the level today: {targets}, not to failure. It still counts.',
  'even.stuck':
    '{n} {workouts} close to the top: your best is {best} of {max}. Try {next} — or stay and get to {high} in every set.',
  'even.stalled':
    '{n} {workouts} with this weight and no new best. It happens: the level holds. You can rest a minute longer between sets, make one workout lighter or swap the exercise for a similar one. Today {targets}.',
  'even.next': 'The weight goes up once every set reaches {high}: then {next}.',
  'even.why':
    'The goal is {goal} {word}: 1 more than the best of your recent workouts with {weight} ({best}). The weight goes up once every set reaches {high}.',
  'even.whyCareful':
    'No increase in the goal: repeat the best of your recent workouts with {weight} ({best}). The weight goes up once every set reaches {high}.',
  'even.whyLowered':
    'The last two workouts were well under the former best, so the goal is counted from the better of them ({best}).',
  'even.lastSet': 'Last set: as many as you can, up to {high}.',
  'even.lastSetCareful': 'The last one is not to failure either.',
  'today.targetEven': '{weight} × {reps}',
  'offer.stay': 'Stay: {weight}',
  'offer.try': 'Try {weight}',
  'reason.easy_later':
    'Easy is good. We decide about the weight after all the sets; save strength for them.',
  'reason.ahead':
    'Going well: {reps} instead of {target}. Next by the plan is {next}, to have enough strength.',
  'reason.above_ceiling':
    '{reps} is over {high}. It counts, but do not go over {high} from here: the other sets need the strength.',
  'coach.easy_later': 'Easy is good. We decide about the weight after all the sets.',
  'coach.ahead': 'Going well. Keep to the plan to have enough strength.',
  'coach.above_ceiling': 'It counts. The other sets need the strength.',
  'verdict.raise': 'Every set reached {high}. Time for {next}.',
  'verdict.raise_easy': 'It was easy, with plenty left. Time for {next}.',
  'verdict.raise_next': 'Well done. Next time {next}.',
  'verdict.raise_limit':
    'Every set reached {high}, but each at your limit. Once more at {weight}, then up.',
  'verdict.raise_big': 'Every set reached {base}. You can take {next} — or go up to {high}.',
  'verdict.raise_held':
    'Every set reached {high}. This one felt wrong, so the weight stays for now.',
  'verdict.raise_held_sick':
    'Every set reached {high}. Getting well matters more now, so the weight stays.',
  'verdict.goal_met':
    'Goal reached: {total} {word}, {more} more than the best of your latest workouts. Next time {targets}.',
  'verdict.same':
    'As the best of your latest workouts: {total}. Holding the level is a result too.',
  'verdict.below': 'It happens: sleep, food, the day. One workout decides nothing. Same goal.',
  'verdict.goal_met_short':
    '{total} {word} in {done} of {sets} sets, {more} more than the best of your latest workouts. A good step.',
  'verdict.same_close':
    'Almost the best of your latest workouts: {total}, {less} fewer. Holding the level is a result too.',
  'verdict.same_held': 'Holding the level: {total}. No more is needed right now.',
  'verdict.below_moved':
    'It happens: sleep, food, the day. One workout decides nothing. Next time {targets}.',
  'verdict.lowered':
    'Lower than usual twice in a row. It happens. A nearer goal next time: {targets}.',
  'verdict.missed': 'One set was under {low}. It happens: same weight and goal next time.',
  'verdict.missed_moved': 'One set was under {low}. It happens. Same weight next time: {targets}.',
  'verdict.weight_down': 'A bit heavy for now. Next time {weight}, building the reps calmly.',
  'verdict.over':
    '{reps} is over {high}, and it counts. No need to go over {high}: keep it for the new weight.',
  'even.classicLink': 'I want it as before',
  'even.sheetTitle': 'Why even sets',
  'even.sheet1':
    'With a goal of {base} in every set, the first one is usually taken to failure and the reps fall after it: 12, 10, 8. Muscles tire more, the risk of injury grows, and the next weight never comes.',
  'even.sheet2':
    'An even goal — say 11, 10, 10 — spreads your strength over all the sets. It is 1 rep more than the best of your recent workouts, so you still grow, only without straining. The last set: as many as you can, up to {high}.',
  'even.sheet3': 'The weight goes up once every set reaches {high}.',
  'even.keep': 'Keep it',
  'even.classic': 'Back to before',
  'even.classicDone':
    'This exercise works as before. Even sets can be turned on again in its settings.',
  'even.setting': 'Even sets',
  'even.settingHint': 'A goal for each set, say 11, 10, 10, instead of one range for all',
  'status.repsUp': 'reps going up',
  'progress.repsWeeks': '+{gain} {reps} at {weight} over {n} {weeks}.',
  'progress.repsDays': '+{gain} {reps} at {weight} in a few days.',
  'weeks.one': 'week',
  'weeks.few': 'weeks',
  'weeks.many': 'weeks',
  'why.repsUp':
    'The best set has not grown yet, but there are more reps at {weight}: {then} before, {now} now. That is growth too.',
  'why.repsKept': 'The best set is a little lower, but the reps at {weight} did not fall.',
  'summary.way.steady': 'Holding',
  'graph.win': 'A win: at {weight} {then} → {now} {reps}.',
};
