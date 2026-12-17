import type { TranslationKey } from './index';

export const enPart5: Partial<Record<TranslationKey, string>> = {
  'feedback.hint':
    'Write where it happened and what you were doing. We read every message. The app version is added automatically.',
  'feedback.send': 'Send',
  'feedback.thanks': 'Thanks, sent',
  'feedback.thanksText': 'We will read it and look into it. It helps make the app better.',
  'feedback.failed': 'Not sent. Check your connection and try again.',
  'feedback.row': 'Report a problem',
  'feedback.rowSub': 'A bug, an idea or a question',
  'delete.row': 'Delete my data',
  'delete.rowSub': 'For good, with the account',
  'delete.title': 'Delete my data',
  'delete.what':
    'Everything is deleted: workouts, programs, your own exercises, settings and the account itself. It cannot be brought back.',
  'delete.export': 'First download your workouts as a file: it comes to your chat with the bot.',
  'delete.exportButton': 'Send the file to the chat',
  'delete.exported': 'The file was sent to your chat with the bot.',
  'delete.word': 'delete',
  'delete.confirm': 'To confirm, type the word "delete"',
  'delete.button': 'Delete everything for good',
  'delete.failed': 'Could not delete. Try again.',
  'delete.doneTitle': 'Data deleted',
  'delete.doneText':
    'The account and everything in it is deleted. If you open the app again you start from zero.',
  'delete.close': 'Close',
  'legal.privacy': 'Privacy policy',
  'legal.terms': 'Terms of use',
  'legal.consent': 'The documents you agreed to:',
  'consent.title': 'Before you start',
  'consent.intro':
    'Tick each item yourself so we know you agree. The app will not open until all four are ticked.',
  'consent.terms': 'I accept the terms of use',
  'consent.terms.hint': 'The rules: what this app is, what you can expect, what is not allowed.',
  'consent.privacy': 'I accept the privacy policy',
  'consent.privacy.hint': 'What we store, why, for how long and how you can control your data.',
  'consent.health':
    'I consent to the processing of the health data I enter myself: pain, how I feel, body weight',
  'consent.health.hint':
    'Entering it is optional. Only the algorithm sees it, to work out suggestions. You can withdraw consent at any time: delete your data in the profile.',
  'consent.age': 'I am at least 16 years old',
  'consent.age.hint': 'Under 16 you may not use the app.',
  'consent.submit': 'Continue',
  'consent.back': 'Back',
  'consent.error': 'Could not save. Check your connection and try again.',
  'legal.updated': 'Edition of 16 December 2026',
  'privacy.title': 'Privacy policy',
  'privacy.who.h': 'Who is responsible for the data',
  'privacy.who.p':
    'Maksim Volash, self-employed in Lithuania (individual activity). Contact for data matters: maksimvolash@gmail.com. He decides why and how data is processed in the Trainy app.',
  'privacy.collect.h': 'What we store',
  'privacy.collect.p':
    'Your Telegram account name and number. Everything you enter yourself: the answers at first launch (goal, experience, sessions per week, body weight, areas to protect), workouts, sets, weights, notes, pain and how you felt after exercises, body weight by date, programs, your own exercises and their pictures, settings. Messages from "Report a problem". The time you last opened the app. A record of your consents: the version of the documents, the time and the items ticked.',
  'privacy.basis.h': 'Why and on what basis',
  'privacy.basis.p':
    'To make the app work: calculate suggestions, show progress, send reminders, weekly summaries and messages that the progress of an exercise changed (you can turn all of them off). This is needed to perform the terms of use (GDPR Art. 6(1)(b)). We process health data only with your explicit consent (Art. 9(2)(a)). Answering messages, keeping the service running and stopping abuse is our legitimate interest (Art. 6(1)(f)). There are no ads and your data is not sold.',
  'privacy.health.h': 'Health',
  'privacy.health.p':
    'Pain, how you feel and body weight are health data. You enter them yourself, and only if you want to. Only the algorithm uses them, to work out your suggestions. The app does not assess your health and does not replace a doctor. You can withdraw consent at any time: delete your data in the profile and it disappears. Everything before withdrawal was processed lawfully.',
  'privacy.share.h': 'Who receives it',
  'privacy.share.p':
    'Telegram: a separate operator that sees you open the bot and the app and delivers the messages of the bot. Hosting provider: the server with the app and the database is located in the European Union, and the provider stores the data on our behalf. Cloudflare: requests to the app come through it, so it technically passes them through its network. No one else. No external AI services are used: the suggestions are calculated by the algorithm itself and your data is not sent there. The "Share workout" picture is made when you tap the button and goes only where you send it.',
  'privacy.keep.h': 'How long we keep it',
  'privacy.keep.p':
    'While you use the app. As soon as you delete your data, it disappears from the server immediately, and from the backups as they are overwritten, within about 15 days. If you have not opened the app for 24 months, the account and its data are deleted automatically; 30 days before that the bot sends a warning in Telegram. Database backups are made every 3 days and kept for about 15 days and then overwritten. Problem reports are deleted with your account.',
  'privacy.rights.h': 'Your rights',
  'privacy.rights.p':
    'You may get a copy of your data (you can download all workouts as a file in the profile), correct it, delete it, restrict processing, object to it, move it and withdraw consent. Deleting and downloading are in the profile. For the rest, write through "Report a problem". If you think we break the law, you can complain to the State Data Protection Inspectorate of Lithuania (vdai.lrv.lt) or to the authority of your own country.',
  'privacy.auto.h': 'Algorithm decisions',
  'privacy.auto.p':
    'Weight and rep suggestions are calculated by an algorithm from your history. It is advice, not a decision with legal effect on you: you decide. People do not look at your data, unless you write to us through "Report a problem".',
  'privacy.age.h': 'Age',
  'privacy.age.p': 'You can use the app from age 16. If you are under 16, you may not use the app.',
  'privacy.safe.h': 'Data protection',
  'privacy.safe.p':
    "Data is available only after Telegram's signature is verified, the connection is encrypted, and database backups are made every 3 days and kept only for that period. If a breach happens, we will tell you and the inspectorate within the time the law requires.",
  'privacy.changes.h': 'Changes',
  'privacy.changes.p':
    'If the policy changes significantly, we will show it in the app and ask for your consent again. Without it the app will not open.',
  'terms.title': 'Terms of use',
  'terms.what.h': 'What this is',
  'terms.what.p':
    'Trainy keeps a log of your strength workouts and suggests what weight and how many reps to take next time. You make the decisions.',
  'terms.who.h': 'Who provides it',
  'terms.who.p':
    'Maksim Volash, self-employed in Lithuania (individual activity). E-mail: maksimvolash@gmail.com.',
  'terms.health.h': 'Not a doctor',
  'terms.health.p':
    "The app's suggestions are general and do not take everything about your health into account. We do not treat or assess health, and the app does not replace a doctor or a coach. If something hurts, stop the exercise and see a specialist. This does not remove liability that cannot be excluded by law, including for harm to life or health caused by our fault.",
  'terms.age.h': 'Age and consent',
  'terms.age.p':
    'You can use the app from age 16. When you sign in you tick separately: the terms, the policy, consent to health data and your age. When the documents change, we ask again.',
  'terms.rules.h': 'Rules',
  'terms.rules.p':
    "Do not try to get other people's data or disrupt the app. Do not put other people's personal data in messages. We may close access for a breach.",
  'terms.work.h': 'How the service works',
  'terms.work.p':
    'The app is currently free and still developing: features may change and there may be failures. Data copies are made every 3 days and kept for about 15 days, but we cannot guarantee uninterrupted operation. A paid version may appear later: we will say so beforehand, update the terms and will not change what you paid for without your consent.',
  'terms.data.h': 'Data',
  'terms.data.p':
    'Your workouts remain yours. How we handle them is described in the privacy policy. You can download and delete your data in the profile.',
  'terms.changes.h': 'Changes to the terms',
  'terms.changes.p':
    'If the terms change significantly, we will show it beforehand and ask for your consent again. Merely continuing to use the app does not accept new terms.',
  'terms.law.h': 'Law and disputes',
  'terms.law.p':
    'The law of Lithuania applies; the mandatory consumer rights under the law of your country remain. Write to us first and we will answer within a reasonable time. You may turn to the consumer protection authority of your country or to a court.',
  'terms.contact.h': 'Contact',
  'terms.contact.p':
    'Write questions and complaints to maksimvolash@gmail.com or through "Report a problem" in the profile.',
  'admin.row': 'For the owner',
  'admin.title': 'Summary',
  'admin.users': 'Users',
  'admin.usersTotal': 'Total',
  'admin.usersWeek': 'New this week',
  'admin.workouts': 'Workouts',
  'admin.workoutsTotal': 'Total',
  'admin.workoutsWeek': 'This week',
  'admin.activity': 'Who visited',
  'admin.never': 'has not visited yet',
  'admin.feedback': 'Messages',
  'admin.noFeedback': 'Nothing yet.',
  'admin.version': 'version {version}',
  'admin.userLine': '{count} workouts',
  'timed.minutes': 'Minutes',
  'timed.seconds': 'Seconds',
  'timed.km': '{distances}',
  'timed.kmOptional': '{distances} (optional)',
  'timed.goal': 'Goal: {time}',
  'timed.last': 'Last time: {text}',
  'timed.reps': 'Reps',
  'timed.byReps': 'Reps',
  'timed.bySeconds': 'Seconds',
  'timed.goalReps': 'Goal: {sets} × {reps}',
  'timed.log': 'Log',
  'timed.start': 'Stopwatch',
  'timed.stop': 'Stop, {time}',
  'timed.remove': 'Remove exercise',
  'profile.home': 'Add to home screen',
  'profile.homeSub': 'Opens like a normal app, without the chat',
  'profile.replay': 'Show the tutorial again',
  'profile.aboutText':
    'Trainy {version}. Hints are calculated by an algorithm from your history, not by AI. This is not medical advice: do not train through pain.',

  'experience.beginner': 'Just starting',
  'experience.up_to_year': 'Training up to a year',
  'experience.one_to_three': 'Training 1–3 years',
  'experience.over_three': 'Training over 3 years',
  'goal.muscle': 'Build muscle',
  'goal.strength': 'Get stronger',
  'goal.fitness': 'Stay in shape',
  'sex.male': 'Male',
  'sex.female': 'Female',

  'onboarding.title': 'Trainy —\na log and a coach',
  'onboarding.welcome':
    'Log your sets, and the coach will calculate the weight, explain every tip and lead you to your goal.',
  'onboarding.start': 'Start',
  'onboarding.next': 'Next',
  'onboarding.back': 'Back to the program',
  'onboarding.prev': 'Back',
  'onboarding.step': 'Step {number} of {count}',
  'onboarding.qExperience': "Let's go! How long have you been in the gym?",
  'onboarding.eExperience':
    'Answer honestly: it decides what weights we start with and how fast we add.',
  'onboarding.eExp_beginner':
    'Great, now is the best time to start! We start with light weights and add every workout while it goes. Machines and dumbbells instead of a tricky barbell.',
  'onboarding.eExp_up_to_year':
    'A good start! First we build up the reps in every set, then add weight. This way progress goes without jerks.',
  'onboarding.eExp_one_to_three':
    'Great, you have a base! First we build up the reps, then add weight. If growth stops I will tell you what to change.',
  'onboarding.eExp_over_three':
    'You have a lot of experience, so the increases will be small and precise. I watch for plateaus and declines and help sort them out.',
  'onboarding.qGoal': 'What are we aiming for?',
  'onboarding.eGoal': 'The goal decides how many sets and reps I put into the program.',
  'onboarding.eGoal_muscle': 'Growing muscle: 3 sets of 8–12 reps. Let us work!',
  'onboarding.eGoal_strength': 'Gaining strength: 5–8 reps in the compound lifts, heavier. Strong!',
  'onboarding.eGoal_fitness': 'Staying in shape: 2 sets of 10–15, shorter workouts.',
  'onboarding.qDays': 'How many times a week can you manage?',
  'onboarding.eDays':
    'I will pick a program for this number. Train irregularly? Pick what happens most often: the days go in a loop, missing one is fine.',
  'onboarding.qMinutes': 'How many minutes per workout?',
  'onboarding.eMinutes':
    'It decides how many exercises are in a day. If you have less time on some day, tap "Short on time".',
  'onboarding.qBar': 'What bar does your gym have?',
  'onboarding.eBar':
    'Usually 20 kg. A light bar is not everywhere: I will start the first weight of barbell exercises from your bar, and if even that is heavy, I will suggest replacing with dumbbells.',
  'onboarding.barKg': '{weight} {unit}',
  'accents.title': 'Muscle priorities',
  'accents.group.chest': 'Chest',
  'accents.group.back': 'Back',
  'accents.group.shoulders': 'Shoulders',
  'accents.group.arms': 'Arms',
  'accents.group.legs': 'Legs',
  'accents.group.glutes': 'Glutes',
  'accents.group.abs': 'Abs',
  'accents.question': 'What do you want to bring up?',
  'accents.hint':
    'You can pick up to two groups or nothing. We take these groups into account when reviewing and improving the program: from them only the lagging muscles are brought up.',
  'accents.max': 'Two groups are picked. To take another one, remove one.',
  'accents.none': 'Not picked',
  'onboarding.accentsNext':
    'The picked groups can be brought up: open the program in "Programs" and tap "Review the program", I will suggest what to add.',
  'onboarding.qAccents': 'What do you want to bring up?',
  'onboarding.eAccents':
    'Picking is optional. We take the picked groups into account when reviewing and improving the program. You can change it later in the profile.',
  'onboarding.qCautions': 'Is there anything to protect? Tell me, I will take it into account.',
  'onboarding.eCautions':
    'We will show notes on exercises for this spot and put easier replacements higher. If it hurts during a workout, tap "It hurts" on the exercise.',
  'onboarding.program': 'A program for you',
  'onboarding.summary': '{days} d in a loop · exercises per day: {exercises} · ≈ {minutes} min',
  'onboarding.allDays': 'Show all days',
  'onboarding.scheme':
    'Sets in the program use one weight. The same is suggested in empty workouts, even if you used to do pyramids. You can change the scheme in the program settings.',
  'onboarding.rotation':
    'In a loop means the days go one after another, however much time passes between workouts.',
  'onboarding.take': 'Take this program',
  'onboarding.otherPrograms': 'Other programs',
  'onboarding.noProgram': 'No program for now',
  'onboarding.history': 'Have history in FitNotes, Hevy or Lifta? Import it',
  'onboarding.qApps': 'Did you log workouts in another app before?',
  'onboarding.eApps':
    'If the history can be exported to a file, import it: I will build a program from how you trained and suggest weights from your sets. FitNotes, Hevy and Lifta work.',
  'onboarding.appsYes': 'Yes, import the history',
  'onboarding.appsNo': 'No, start from zero',
  'onboarding.fromHistory': 'A program from your history',
  'onboarding.fromHistorySub':
    'I looked at how you trained and picked a program that is close to it. Not right? There are others below, the closest on top. Their sets use one weight: the same is suggested in empty workouts, even if you used to do pyramids.',
  'onboarding.hasProgram': 'You already have the program "{name}".',
  'onboarding.ready': 'All set, go!',
  'onboarding.first': 'First workout: {day}.',
  'onboarding.firstLight':
    'First workout: {day}. We start with light weights and find the working ones as we go. If you already remember your working weights, set them yourself: the program will adapt.',
  'onboarding.readyHistory': 'Hints are ready for {count} exercises from your history.',
  'onboarding.readyEmpty':
    'A hint for an exercise appears after the first workout with it and gets more exact with every next one.',
  'onboarding.finish': 'To the home screen',

  'tour.title': 'What the coach can do',
  'tour.dots': 'Scene {number} of {count}',
  'tour.next': 'Next',
  'tour.go': "Let's meet",
  'tour.weight.title': 'Knows how much to take',
  'tour.weight.text':
    'Last time it was 12, 12 and 11, so today it is 2.5 {unit} more. No tables and no guessing, and every time I will explain why.',
  'tour.gap.title': 'Remembers breaks',
  'tour.gap.text':
    'Gone for a month? You will not jump straight to the old weight: we come back smoothly and catch up fast.',
  'tour.plateau.title': 'Notices plateaus',
  'tour.plateau.text':
    'Three weeks without an increase? I will say it honestly and suggest what to change.',
  'tour.time.title': 'The time is yours',
  'tour.time.text':
    'Short on time? One tap and the workout is shorter. The main work stays, the extra goes.',
  'tour.rules.title': 'Not just a log',
  'tour.rules.text':
    'A personal coach that remembers all your history and thinks for you. You always decide.',
  'scene.weight.name': 'Bench press',
  'scene.weight.last': 'Last time',
  'scene.weight.unit': '{unit} × 8–12',
  'scene.weight.why': 'All sets reached the top, we add.',
  'scene.gap.chip': '5 week break',
  'scene.gap.start': '50 {unit}',
  'scene.gap.note': 'We return to 60 {unit} in a couple of workouts.',
  'scene.plateau.chip': 'holding for 5 weeks',
  'scene.plateau.title': 'Coach tip. ',
  'scene.plateau.advice': 'Add a set or change the exercise.',
  'scene.time.before': '≈ 62 min',
  'scene.time.after': '≈ 40 min',
  'scene.time.l1': 'Bench press',
  'scene.time.l2': 'Lat pulldown',
  'scene.time.l3': 'Smith machine shoulder press',
  'scene.time.l4': 'Cable triceps extension',
  'scene.time.l5': 'Lateral raises',
  'scene.time.done': 'The main work is done',
  'scene.rules.counts': 'An algorithm counts: numbers are not made up',
  'scene.rules.explains': 'Explains every tip',
  'scene.rules.you': 'You decide, not the app',
  'scene.rules.pain': 'It hurts? Then stop. We do not train through pain',
  'reading.title': 'Reading your history…',
  'reading.done': 'Done reading!',
  'reading.workouts': 'Workouts',
  'reading.sets': 'Sets',
  'reading.records': 'Records',
  'reading.period': 'History from {first} to {last}',
  'reading.experience': 'How long have you been training?',
  'reading.byExperience':
    'The file covers {span}. If you trained before that too, pick how long in total.',
  'reading.experienceDiffers':
    'The questionnaire said "{said}", the file says "{history}". Tap the right one.',
  'reading.often': 'How often do you train?',
  'reading.byHistory':
    'By the history it is about {count} times a week. Is that so? Pick how many it really is.',
  'reading.differs':
    'The questionnaire said {said}, the history says {history}. Tap the right number.',
  'reading.most': 'You train most often',
  'reading.forgotten': 'You hardly touch',
  'reading.break':
    'Before {date} your history has a break: over 4 weeks without workouts. After such a pause strength and weight do not come back at once. So I count progress and "stagnation" from {date}, not from the very start: otherwise old records would look like a failure, although you were simply resting.',
  'reading.stuck': 'No growth: {count}',
  'reading.stuckText': 'That many exercises stopped growing. I will suggest what to change.',
  'reading.allGood': 'Every exercise is growing. Keep it up!',

  'guide.title': 'How to use',

  'guide.tabs': 'Four tabs at the bottom',
  'guide.tabs.intro':
    'Trainy logs your workouts and suggests what weight to take. An ordinary algorithm calculates from your history, not AI. You always decide.',
  'guide.tabs.today': 'what to do now: the next workout.',
  'guide.tabs.progress': 'whether exercises grow, sets per week, the calendar and past workouts.',
  'guide.tabs.programs': 'which days and exercises your workouts consist of.',
  'guide.tabs.profile': 'gym, rest, what to protect, coach hints, import and export.',

  'guide.today': 'The "Today" screen',
  'guide.today.target': '50 {unit} × 8–12 × 3',
};
