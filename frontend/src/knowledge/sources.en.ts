/** What each study says, in English. Same ids as `sources.ts`. */
export const SAYS_EN: Record<string, string> = {
  yang2016:
    'Stretched heart cells of newborns: you can see new segments added to an existing strand of the cell and the strand splitting lengthwise. These are heart cells, not skeletal muscle, so it is a picture of a mechanism, not direct proof.',
  schoenfeld2010:
    'Review: muscle growth is influenced by mechanical tension, muscle damage and metabolic stress.',
  schoenfeld2013:
    'Review: the main push for growth comes from mechanical tension; the burn (metabolic stress) may add to it.',
  damas2018:
    'Review: in the first ~4 sessions the area of a muscle grows mostly from swelling after damage; real growth is visible after about 18 sessions. Damage does not cause growth or boost it.',
  flann2011:
    'Two groups did the same work for 8 weeks; one had no muscle damage (it was prepared gradually first), the other had signs of damage and pain. Muscle and strength gains were the same. The load was eccentric work on a cycle ergometer.',
  macdougall1995:
    'Six men, one arm: muscle protein synthesis +50% after 4 hours, more than double after 24 hours, almost back to the starting level by 36 hours.',
  fink2018:
    'Review: short-lived hormone spikes after training are not directly linked to muscle growth.',
  vanevery2024:
    "Review of how the body's own hormones (testosterone, growth hormone, IGF-1, estrogen) affect muscle growth from training.",
  schoenfeld2019:
    'Meta-analysis of 25 studies: with the same weekly volume, training frequency does not significantly affect muscle growth.',
  evangelista2021:
    '67 beginners, 8 weeks: a split (twice a week per muscle) and full body (four times) gave the same result with equal volume.',
  ramos2022:
    'Meta-analysis of 14 studies (392 people): with equal volume, split and full body do not differ in strength or muscle growth. Choose by preference.',
  pelland2024:
    'Meta-regression of 67 studies (2,058 people): the more sets per week, the more muscle and strength growth, but the return diminishes. For muscle growth, frequency per muscle seems almost unimportant.',
  bernardez2022:
    'Umbrella review of 14 meta-analyses: at least 10 sets per week per muscle; very slow reps (10 seconds or more) are not needed; exercise order, time of day and type of periodization do not directly affect growth.',
  currier2023:
    'Network meta-analysis: any training scheme is better than nothing; they affect muscle growth similarly; heavy loads are better for strength.',
  acsm2026:
    'Position stand of the American College of Sports Medicine (2026) based on 137 reviews: resistance training improves muscle strength and size.',
  silva2025:
    'Meta-analysis of 26 studies: in general muscle growth is the same with lifting and with lowering the weight.',
  kassiano2022:
    'Review of 8 studies: a planned change of exercises may help, frequent random rotation hurts.',
  sevilmis2024:
    '13 football players: how a person rates the work of a muscle does not match the real activity on sensors (EMG).',
  rosa2022:
    "Meta-analysis of 7 studies: growth of the whole muscle is the same with single-joint and multi-joint exercises. Description from the video author's list, the original was not opened.",
  carvalho2022:
    'Meta-analysis with equal volume: muscle growth is the same with light, medium and heavy weights; strength grows better on heavy ones.',
  refalo2021:
    'Meta-analysis of 45 studies: muscle growth is similar with weights above and below 60% of the maximum; strength grows better on heavy ones.',
  lopez2021:
    'Meta-analysis of 28 studies, sets to failure: muscle growth does not depend on weight; strength grows better on medium and heavy weights.',
  schoenfeld2021:
    'Review: the division "heavy for strength, medium for mass, light for endurance" is not confirmed by research; a result is possible across a wide range of weights.',
  nuzzo2024reps:
    'Meta-regression of 269 studies: the number of reps to failure at a given percent of maximum depends little on sex, age and training status; the bench press and the leg press have their own tables.',
  nuzzo2024fatigue:
    "Analysis of 29 studies: in sets to failure with the same weight, sets 2–6 gave about 70, 55, 50, 45 and 45% of the first set's reps. A longer rest softens the drop. The author asks to use it as a guide, with caution.",
  buskard2017:
    "Rest by pulse instead of fixed pauses. Description from the video author's list, the original was not opened.",
  ahtiainen2016:
    'Data of 287 people: muscle growth from training 4.8% on average (from −11 to +30%), strength 21%; the response differs a lot between people, age and sex do not explain it.',
  warm2014:
    '15 men: warm-up (specific, aerobic or mixed) did not change the number of reps to failure in the bench press, squat and biceps curl.',
  mccrary2015:
    'Systematic review of 31 studies: a warm-up with a sufficiently heavy weight improves strength and power; no studies on injury protection for the upper body were found.',
  warm2020:
    '40 men: a warm-up with a set at the working weight and a light set before the bench press and squat gave better speed results than a light warm-up.',
  supersets2025:
    'Meta-analysis of 19 studies: supersets save time, but load, fatigue and muscle damage are higher. Pairs of opposing muscles keep volume best.',
  pairs2022:
    '18 men: in pairs of exercises for opposite muscles a rest of 1 minute lowered total volume, 2–3 minutes gave better efficiency.',
  notime2021:
    'Review: if you are short on time, choose multi-joint exercises; weekly volume matters more than frequency; at least 4 sets per muscle per week.',
  minimal2024: 'Review: small doses (one set, once a week) raise strength better than no training.',
  minimal2023:
    'Records of 14,690 people, once a week one set to failure in six exercises: strength grew for years, fastest at first.',
  spiering2021:
    'Review: strength and muscle size in young people are kept with a much lower volume than is needed for growth.',
  bickel2011:
    '70 adults: in young people 1/3 and 1/9 of the usual load kept muscle growth, in older people it did not.',
  bosquet2013:
    'Meta-analysis of 103 studies: a break in training lowers strength, the amount depends on age, training status and duration.',
  detrain2022:
    'Meta-analysis in older adults: muscle size drops noticeably after 31–52 weeks of break, after 12–24 weeks the drop is not significant.',
  break2024:
    '55 people: after a 10-week break muscles and strength came back faster than they were gained the first time; the end result was the same as without a break.',
  memory2024:
    '12 people: after a 16-week break the muscle fibres kept the nuclei gained in training; this explains the quick return of form.',
  grgic2017:
    'Meta-analysis of 13 studies: linear and undulating periodization affect muscle growth equally.',
  moesgaard2022:
    'Meta-analysis of 35 studies: with equal volume, periodization improves one-rep strength slightly more but does not affect muscle growth. An undulating scheme beats a linear one for strength only in trained people.',
  coleman2024:
    '39 trained people: a week without training in the middle of 9 weeks did not affect leg muscle growth, but leg strength grew less than without it.',
  deload2026:
    '19 untrained men: in weeks 4 and 8 one session of 2 sets instead of two sessions of 6–8. Muscles and the 10-rep weight grew as much as with constant load.',
  rogerson2024:
    'Survey of 246 competing athletes: all of them deload, on average every 5.6 weeks for 6.4 days; they lower weight, sets and effort and keep the number of workouts. A survey shows habits, not benefit.',
  bell2023:
    'Agreed opinion of coaches (34 at the start, 21 at the end): a deload is a time of lower load to ease tiredness and prepare for the next workouts. It is an opinion, not an experiment.',
  reynolds2006:
    '70 people: weight falls non-linearly with the number of reps; the maximum is estimated more accurately from 5 reps than from 10 or 20.',
  pred2008: '103 women: formulas that estimate the maximum from reps work, but accuracy differs.',
  reliab2020: 'Systematic review: a max test is highly repeatable in people of any experience.',
  craven2022:
    'Meta-analysis: lack of sleep worsens results in exercise; morning sessions suffer noticeably less than evening ones.',
  saw2016:
    'Systematic review: subjective well-being reflects load more accurately than objective measures.',
};
