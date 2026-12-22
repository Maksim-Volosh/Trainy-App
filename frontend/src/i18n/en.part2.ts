import type { TranslationKey } from './index';

export const enPart2: Partial<Record<TranslationKey, string>> = {
  'coach.first_time_light':
    'First time. You can start with {weight}. If you already know your working weight, set it yourself and start from it: the program will adapt. Do a set and mark how many more you could do.',
  'coach.probe_up': 'That went easy. Try heavier: {weight}.',
  'coach.probe_found': 'Found your working weight: {weight}.',
  'coach.first_time':
    'First time. Take a weight you can do {low}–{high} reps with and still have 2–3 left. After the first set I will say if it should be lighter or heavier.',
  'coach.top_reached':
    'Last time every set reached {top}. We add {step} {unit}: start with {low} reps and build up. For the first one or two workouts a little under {low} is normal.',
  'coach.ladder_add_reps':
    'Same weight. Get to {top} reps in the last, heavy set of the pyramid, then we add.',
  'coach.ladder_top':
    'The heavy set of the pyramid reached {top}. Adding {step} {unit}: start with {low} reps and build up.',
  'coach.sets_short':
    'Reps are enough already ({top}), but with this weight you did {done} of {sets} sets. Do all {sets} and we add.',
  'coach.proven':
    'Last time you did {last} {unit}, but {day} you already worked with {usual} {unit} in several sets, so we take that weight. Bring all sets to {high} and we add.',
  'coach.secure_first':
    'You also had {usual} {unit} before, but after a break it is unknown how it goes. Settle {weight}: all sets at {high}, then we add.',
  'coach.all_done':
    'Last time every set was done. We add {step} {unit}. For the first one or two workouts a little under {low} is normal.',
  'coach.add_reps': 'Same weight. Get to {top} reps in all sets, then we add.',
  'coach.add_reps_after_failure':
    'Taking {weight}: you got {done} reps on it after failing at {after} {unit}. If it is hard, we go lower. Get to {top} reps in all sets, then we add.',
  'coach.more_reps':
    'The next weight is {percent} % heavier right away ({step} {unit}). First get to {top} reps. If there is a smaller step, change it in the exercise settings.',
  'coach.more_reps_zero': 'First get to {top} reps, then we add {step} {unit}.',
  'coach.too_easy': 'Last time it was easy, with a good reserve. Adding {step} {unit}.',
  'coach.limit_reached':
    'Everything was done, but every set was at the limit. We hold this weight once, then add.',
  'coach.missed_once':
    'Last time it was {weight} × {reps}, and {low} is the bottom. It happens: same weight again.',
  'coach.missed_once_before':
    'Last time it was {weight} × {reps}, and on {day} you did {weight} × {best}. Looks like an off day: {weight} again.',
  'coach.missed_twice':
    'Twice in a row below {low}. We go back to {weight} and build up calmly again.',
  'coach.missed_far':
    'Last time it was about {reps} reps, and {low} is the bottom. This weight is heavy for now: we take {weight} and build up the reps.',
  'coach.missed_growing':
    'Reps have grown since last workout: still getting used to the new weight, we do not lower it.',
  'coach.new_weight_again':
    'Second workout with the new weight: {weight} again. The goal is {low} in every set.',
  'coach.new_weight_back':
    'The new weight is hard to get used to for now: reps are not growing. We go back to {weight}, build up the reps and try again.',
  'coach.rotation_hold':
    'You did not do this exercise for {days} days although the muscles worked. We repeat the last weight first.',
  'coach.long_gap_hold':
    'You did not do this exercise for {weeks} wk although the muscles worked. Taking your usual weight: {weight} {unit}, we add in a couple of workouts.',
  'coach.long_gap_ease':
    'You did not do this exercise for {weeks} wk although the muscles worked. Start a bit lighter than your usual {usual} {unit}, with {weight} {unit}. We get the weight back in a couple of workouts.',
  'coach.break_hold': 'The muscles rested for {days} days, so no increase today: taking {weight}.',
  'coach.break_reduce':
    'The muscles rested for {days} days, so we start lighter: {weight}. If it goes well, in {n} {workouts} we return to {before} {unit}.',
  'coach.break_reduce_short': 'The muscles rested for {days} days, so we start lighter: {weight}.',
  'coach.break_would_add':
    'Before the break all sets reached {high}, and I would add weight, it would be {would_be}.',
  'coach.break_reduce_but':
    'But since the muscles rested for {days} days, we start lighter: {weight}. If it goes well, in {n} {workouts} we return to {before} {unit}.',
  'coach.break_reduce_short_but':
    'But since the muscles rested for {days} days, we start lighter: {weight}.',
  'workouts.one': 'workout',
  'workouts.few': 'workouts',
  'workouts.many': 'workouts',
  'coach.break_reduce_personal':
    'The muscles rested for {days} d. After your past breaks (times: {times}) you came back almost without loss, so we reduce less than usual.',
  'coach.returning': 'Returning to {before} {unit}. All sets worked, adding {step} {unit}.',
  'coach.short_sick':
    'You were ill recently, so today is the same weight, no increase. If you had a fever or trouble breathing, ask a doctor first.',
  'coach.short_injury': 'After an injury it is better not to rush: no increase today.',
  'coach.injury_warning': 'If it hurts, do not do this exercise, replace it.',
  'coach.pain_back':
    'It was unpleasant here, so we go back to the weight you worked with before: {weight} {unit}. Do not push through pain.',
  'coach.pain_hold': 'It was unpleasant here, so we do not add weight. Do not push through pain.',
  'coach.readiness_hold': 'You said you feel so-so. No increase today: keeping {weight}.',
  'coach.at_floor':
    'There is nowhere lighter to go. Do what you can or replace it with an easier variant.',
  'coach.no_help': 'You do not need the help any more: do it without it.',
  'coach.too_heavy': 'A bit heavy. Next we take {weight} to fit {low}–{high}.',
  'coach.offer_more':
    'Great, it goes easy. You can stay at {keep} {unit} or be bolder: {weight} {unit}.',
  'coach.goal_kept_reserve':
    'The goal was {weight} {unit} for {goal_reps}. You did {done_weight} × {done_reps} and could do {reserve} more. That is easy, take {weight} for {goal_reps}.',
  'coach.goal_kept':
    'The goal was {weight} {unit} for {goal_reps}. You did {done_weight} × {done_reps}. That is easy, take {weight} for {goal_reps}.',
  'coach.rest_more': 'Reps fell from {first} to {reps}. Rest longer: +{extra} s.',
  'coach.new_weight_ok': 'That is normal: we are getting used to the new weight.',
  'coach.enough_for_today':
    'Reps dropped a lot. That is enough of this exercise for today, you can move on to the next.',
  'coach.took_weight': 'Taking a bigger weight: {low}–{high} reps again.',
  'coach.off_range':
    'Last time your working weight was {usual} {unit}, we take it as the base: {heavy} {unit} × {reps} is still heavy.',
  'coach.off_range_rest': 'But the muscles rested for {days} days, so we start lighter: {weight}.',
  'coach.off_range_more': 'And it is time to add: {weight}.',
  'coach.would_be': 'Without this it would be {would_be}.',

  'hint.title': 'Goal for now',
  'hint.sets': 'sets: {count}',
  'hint.leadIns': 'Lead-ins: {sets}',
  'hint.next': 'Do {high} in all sets, and next time it is {weight}.',
  'hint.whyFirst':
    'I have no sets of yours in this exercise yet, so the weight is taken with a margin: this way the first set goes calmly. Do it and mark how many more you could do: from your answer I will say how much to add.',
  'hint.whyNoHistory':
    'There are no past workouts with this exercise yet, so the weight comes from the plan. After the first sets the hint gets more exact.',
  'hint.why': 'Why?',
  'hint.beatLast': 'Last time: {reps}. Try to do one more rep in at least one set.',
  'done.praise': 'Well done!',
  'done.beat': '{now} {word} in total, {more} more than last time.',
  'reps.one': 'rep',
  'reps.few': 'reps',
  'reps.many': 'reps',
  'hint.pyramid': 'Pyramid: progression follows the heavy set.',

  'reason.first_time_light':
    'First time. You can start with {weight}. If you already know your working weight, set it yourself and start from it: the program will adapt. Do a set and mark how many more you could do.',
  'reason.probe_up':
    'That went easy. Try heavier: {weight}. This way we find the working weight in a couple of sets.',
  'reason.probe_found':
    'Found your working weight: {weight}. The light sets before it are logged as warm-up.',
  'workout.keep': 'Keep {weight}',
  'workout.howTo': 'How to do it',
  'workout.howToHint': 'See the technique and the animation in the Exercise tab above.',
  'reason.first_time': 'Take a weight you can do {low}–{high} reps with and still have 2–3 left.',
  'reason.top_reached': 'All working sets reached {top}, so +{step} {unit}.',
  'reason.add_reps': 'Same weight: get to {top} in all sets.',
  'hint.fewerSets': 'You do {done} sets, but the plan has {sets}. Make it {done}?',
  'hint.fewerSetsYes': 'Yes, {done}',
  'hint.fewerSetsNo': 'No, keep {sets}',
  'hint.fewerSetsDone': 'Done: the plan has {done} sets. Now the weight will grow.',
  'coach.far_above':
    'Last time it was {reps} reps, far above {high}: the weight is clearly light. We go straight to {weight} {unit} to get back to {low}–{high}.',
  'reason.far_above': 'Far more reps than {high}: adding by strength at once, no more than +15 %.',
  'reason.sets_short': 'Reps reached {top}, sets were {done} of {sets}.',
  'reason.proven':
    'Last time it was {last} {unit}, but {day} you already worked with {usual} {unit}.',
  'reason.secure_first': 'It was also {usual} {unit}, but there was a break after that.',
  'reason.all_done': 'All sets done, so +{step} {unit}.',
  'reason.limit_reached': 'Every set at the limit: we hold this weight once.',
  'reason.short_sick': 'A pause of {days} d because of illness: same weight, no increase yet.',
  'reason.short_injury': 'A pause of {days} d because of an injury: no increase yet.',
  'reason.too_easy': 'Too easy: you can add {step} {unit}.',
  'reason.missed_once': 'One set was below {low}. It happens, repeat this weight.',
  'reason.missed_twice': 'Twice in a row below {low}: we step back and build up the reps.',
  'reason.other_range': 'You steadily do {sets}×{reps}: the weight is not lowered.',
  'coach.other_range':
    'This is the second time you do {sets}×{reps}, while the plan has {low}–{high} reps. Looks like your style, so the weight stays: {weight} {unit}.',
  'hint.otherRange':
    'Put {sets}×{reps} in the plan? Then the weight grows after every workout with all sets done.',
  'hint.otherRangeYes': 'Yes, {sets}×{reps}',
  'hint.otherRangeNo': 'No, keep {low}–{high}',
  'hint.otherRangeKept': 'Fine, {low}–{high} stays. Next time I will pick a weight for {low} reps.',
  'hint.otherRangeDone': 'Done: the plan has {sets}×{reps}.',
  'reason.offer_more_far':
    'Far more reps than {high}: the weight is clearly light. Take {weight} {unit} right away, or more carefully: {careful} {unit}.',
  'reason.missed_far': 'Far fewer reps than {low}: two steps lighter at once.',
  'reason.missed_growing': 'New weight: reps are growing, the weight stays.',
  'reason.new_weight_again':
    'New weight: the first workout with it was under {low}, we try once more.',
  'reason.new_weight_back':
    'New weight under {low} two workouts in a row, no growth: back to the former one.',
  'reason.rotation_hold':
    'The exercise was not done for {days} days although the muscles worked: repeat the last weight first.',
  'reason.long_gap_hold':
    'The exercise was not done for {weeks} wk although the muscles worked: we take the usual weight and add later.',
  'reason.long_gap_ease':
    'The exercise was not done for {weeks} wk although the muscles worked: we start a bit lighter than the usual weight.',
  'reason.break_hold': 'The muscles rested for {days} days: no increase for now.',
  'reason.break_reduce': 'The muscles rested for {days} days: we start lighter, with {weight}.',
  'reason.break_reduce_personal':
    'A pause of {days} d, but after past breaks the loss is small: we reduce less.',
  'reason.returning': 'Returning to {before} {unit}: adding {step} {unit}.',
  'reason.injury_warning': 'If it hurts, do not do this exercise, replace it.',
  'reason.off_range': 'Taking {usual} {unit} as the base.',
  'reason.off_range_rest': 'Taking {usual} {unit} as the base, a bit lighter after rest.',
  'reason.off_range_more': 'Taking {usual} {unit} as the base and adding.',
  'reason.pain_hold': 'It was unpleasant: no weight increase.',
  'reason.readiness_hold': 'You feel so-so: no increase.',
  'reason.at_floor': 'There is nowhere lighter to go.',
  'reason.no_help': 'You do not need the help any more: do it without it.',
  'reason.rest_more': 'Reps fell from {first} to {reps}. Rest longer: +{extra} s.',
  'reason.enough_for_today':
    'Reps dropped a lot. That is enough of this exercise for today, you can move on to the next.',
  'reason.took_weight': 'A bigger weight is taken: {low}–{high} reps again.',
  'reason.too_heavy': 'A bit heavy. Next we take {weight} to fit {low}–{high}.',
  'reason.too_heavy_last':
    'The last set was under {low}, that happens at the end. If you do one more set, take {weight}.',
  'reason.rest_more_choice':
    'Reps fell from {first} to {reps}. You can go lighter or keep the weight.',
  'reason.too_heavy_back':
    'Still too heavy, even for a new weight. The other sets today at {weight}, next time we try {new} {unit} again.',
  'reason.new_weight_ok':
    'That is normal: we are getting used to the new weight. Even if {low} does not come, we repeat it next workout.',
  'reason.too_heavy_record':
    'Well done, a record! But steady growth needs {low}–{high} reps, so next we take {weight}.',
  'reason.offer_more':
    'Great, it goes easy. You can stay at {keep} {unit} or be bolder: {weight} {unit}.',
  'reason.goal_kept_reserve':
    'The goal was {weight} {unit} for {goal_reps}. You did {done_weight} × {done_reps} and could do {reserve} more. That is easy, take {weight} for {goal_reps}.',
  'reason.goal_kept':
    'The goal was {weight} {unit} for {goal_reps}. You did {done_weight} × {done_reps}. That is easy, take {weight} for {goal_reps}.',
  'workout.take': 'Take {weight}',

  'weight.kg': '{weight} {unit}',
  'weight.help': 'help {weight} {unit}',

  'set.warmup': 'warm-up',
  'set.drop': 'drop set',
  'set.failure': 'to failure',

  save: 'Save',
  saved: 'Saved',
  notSaved: 'Not saved. Check your internet and the values.',

  'muscle.chest': 'Chest',
  'muscle.lats': 'Lats',
  'muscle.upper_back': 'Upper back',
  'muscle.front_delt': 'Front delts',
  'muscle.side_delt': 'Side delts',
  'muscle.rear_delt': 'Rear delts',
  'muscle.biceps': 'Biceps',
  'muscle.triceps': 'Triceps',
  'muscle.quadriceps': 'Quads',
  'muscle.hamstrings': 'Hamstrings',
  'muscle.glutes': 'Glutes',
  'muscle.adductors': 'Adductors',
  'muscle.calves': 'Calves',
  'muscle.abs': 'Abs',

  'equipment.barbell': 'Barbell',
  'equipment.dumbbell': 'Dumbbells',
  'equipment.machine': 'Machine',
  'equipment.cable': 'Cable',
  'equipment.smith': 'Smith',
  'equipment.bodyweight': 'Bodyweight',
  'equipment.other': 'Other',

  'movement.horizontal_press': 'Press forward',
  'movement.vertical_press': 'Press up or down',
  'movement.horizontal_pull': 'Pull to you',
  'movement.vertical_pull': 'Pull from above',
  'movement.squat': 'Squat',
  'movement.hip_hinge': 'Hip hinge (deadlifts)',
  'movement.elbow_flexion': 'Arm curl',
  'movement.elbow_extension': 'Arm extension',
  'movement.raise': 'Raises',
  'movement.fly': 'Flyes',
  'movement.leg_isolation': 'Leg isolation',
  'movement.abs': 'Abs',
  'movement.other': 'Other',

  'form.photo': 'Picture',
  'form.photoAdd': 'Choose a photo',
  'form.photoChange': 'Another photo',
  'form.photoRemove': 'Remove photo',
  'form.photoFrame': 'Change frame',
  'crop.title': 'Frame',
  'crop.hint':
    'Drag the picture and change the scale with the slider. This is how it looks on the exercise card. The list shows the middle: the dashed box.',
  'crop.frame': 'Picture frame: move it with the arrow keys',
  'crop.thumb': 'Thumbnail',
  'crop.zoom': 'Scale',
  'crop.done': 'Done',
  'form.hasDistance': 'Log kilometres',
  'form.recordType': 'How to log',
  'recordType.weighted': 'Weight and reps',
  'recordType.reps': 'Reps only (no weight)',
  'recordType.flex': 'Reps or time',
  'recordType.time': 'By time (plank, hang)',
  'recordType.cardio': 'Cardio (time and kilometres)',
  'weightType.total': 'Total weight',
  'weightType.per_dumbbell': 'Weight of one dumbbell',
  'weightType.added': 'Added weight only',
  'weightType.assisted': 'Machine assistance',

  'tab.today': 'Today',
  'tab.progress': 'Progress',
  'tab.programs': 'Programs',
  'tab.profile': 'Profile',

  'today.dayOf': 'Day {number} of {total}',
  'today.minutes': '≈ {count} min · Shorten',
  'today.shortened': '≈ {count} min · shortened',
  'today.removed': 'Removed for today: {names}',
  'short.title': 'How much time do you have?',
  'short.all': 'As long as needed',
  'short.fits': 'You will fit everything',
  'short.warmup': 'Warm-up: 1 set instead of 2',
  'short.rest': 'Shorter rest: {times}',
  'short.and': ' and ',
  'short.sets': '{name}: {after} sets instead of {before}',
  'short.removed': 'Removed for today: {name}',
  'short.superset': 'Superset: {names}',
  'short.total': 'About {count} min in total',
  'short.tooLittle':
    'Even so it is about {count} minutes. Remove something yourself or take more time',
  'short.explain':
    'First we cut what affects growth the least: warm-up, extra rest, repeated isolation. The main work stays. The program does not change.',
  'short.start': 'Start for {count} min',
  'short.cancel': 'Cancel',
  'workout.removed': 'Removed for today',
  'workout.restore': 'Restore',
  'summary.short': 'Short but complete: all the main work is done',
  'warmup.title': 'Warm-up',
  'warmup.ask': 'Remove the warm-up on this exercise?',
  'warmup.today': 'Only today',
  'warmup.one': 'Keep one set',
  'warmup.oneHint': 'One light set, closer to the working weight. Saved for the program',
  'warmup.none': 'Remove for good',
  'warmup.noneProgram': 'Saved in the program; bring it back in the exercise menu',
  'warmup.noneHint': 'Bring it back in the exercise menu of the program',
  'warmup.keep': 'Keep',
  'program.reorderDays': 'Reorder days',
  'program.reorderTitle': 'Order of the days',
  'program.reorderHint': 'Hold a day and drag it',
  'program.warmup': 'Warm-up',
  'program.warmupFull': 'Full',
  'program.warmupOne': 'One set',
  'program.warmupNone': 'None',
  'program.priority': 'Main: do not remove when short on time',
  'profile.minutesHint':
    'The program is chosen for this time and the workout is shortened when you tap "Shorten".',
  'today.last': 'last workout {date}',
  'today.start': 'Start',
  'today.otherDay': 'Another day',
  'today.empty': 'Empty workout',
  'today.noProgram': 'Create a program or start an empty workout.',
  'today.noDays': 'The active program has no days yet.',
  'today.createProgram': 'Create a program',
  'today.continue': 'Continue workout',
  'today.nowSet': 'Set {number} of {total}',
  'today.running': 'Workout in progress',
  'today.startedAt': 'Started at {time}',
  'area.shoulder': 'Shoulder',
  'area.elbow': 'Elbow',
  'area.wrist': 'Wrist',
  'area.knee': 'Knee',
  'area.back': 'Lower back',
  'area.other': 'Other',
  'workout.pain': 'It hurts',
  'pain.title': 'What bothers you?',
  'pain.warning':
    'Do not push through pain. If the pain is sharp, at night or at rest, there is weakness or numbness, or it does not go away in 2–3 weeks, see a doctor.',
  'pain.whatNow': 'What do we do now?',
  'pain.replace': 'Replace',
  'pain.replaceHint': 'The exercises that load this spot less are on top',
  'pain.stop': 'Skip the exercise',
  'pain.stopHint': 'We do not do this exercise any more today',
  'pain.easier': 'Make it easier',
  'pain.easierHint': 'Only if it does not hurt at all with less weight',
  'pain.gone': 'No longer bothers me',
  'pain.last': 'Last time this was unpleasant ({area}). If it hurts, replace or remove it.',
  'pain.now': 'It was unpleasant ({area}). If it hurts, replace or remove it.',
  'badge.pain': 'was unpleasant',
  'today.replaceToday': 'Replace today',
  'limit.ask': '{area}: how is it now?',
  'limit.gone': 'Gone',
  'limit.still': 'Still bothers me',
  'cautions.title': 'What to protect?',
  'cautions.hint': 'We show notes in the workout and put easier replacements for this spot higher.',
  'adjust.titleAll': 'What was changed',
  'adjust.title': 'What was changed',
};
