import { getUnit } from '../units';
import { getLanguage } from '../i18n';
import { notify, type Notice } from '../notify';
import type { components } from './schema';

type Schemas = components['schemas'];

export type Status = components['schemas']['Status'];
export type Reason = components['schemas']['ReasonResponse'];
// The current stage, since the latest long pause, or the whole history.
export type Scope = 'stage' | 'all';
export type User = Schemas['UserResponse'];
export type ExerciseSummary = Schemas['ExerciseSummaryResponse'];
export type Exercise = Schemas['ExerciseResponse'];
export type ExerciseRequest = Schemas['ExerciseRequest'];
export type ExerciseSettings = Schemas['ExerciseSettingsData'];
export type Muscle = Schemas['Muscle'];
export type Equipment = Schemas['Equipment'];
export type MovementType = Schemas['MovementType'];
export type WeightType = Schemas['WeightType'];
export type RecordType = Schemas['RecordType'];
export type History = Schemas['HistoryData'];
export type Suggestion = Schemas['SuggestionData'];
export type Program = Schemas['ProgramResponse'];
export type ProgramAnalysis = Schemas['AnalysisResponse'];
export type Finding = Schemas['FindingData'];
export type Improvement = Schemas['ImprovementResponse'];
export type ImproveRequest = Schemas['ImproveRequest'];
export type ImprovePreview = Schemas['ImprovePreviewResponse'];
export type Adjustment = Schemas['AdjustmentData'];
export type ProgramRequest = Schemas['ProgramRequest'];
export type ProgramSummary = Schemas['ProgramSummaryResponse'];
export type ProgramDefaults = Schemas['ProgramDefaultsResponse'];
export type Schedule = Schemas['Schedule'];
export type Scheme = Schemas['Scheme'];
export type Progression = Schemas['Progression'];
export type ImportPreview = Schemas['ImportPreviewResponse'];
export type ImportReport = Schemas['ImportReportResponse'];
export type ImportChoice = Schemas['ChoiceData'];
export type Today = Schemas['TodayResponse'];
export type TodayDay = Schemas['TodayDayData'];
export type MuscleVolume = Schemas['MuscleData'];
export type Workout = Schemas['WorkoutResponse'];
export type RecordInfo = Schemas['RecordData'];
export type WorkoutExercise = Schemas['WorkoutExerciseData'];
export type LoggedSet = Schemas['LoggedSetData'];
export type SetValues = Schemas['SetValuesData'];
export type NewSet = Schemas['NewSetRequest'];
export type SetType = Schemas['SetType'];
export type WorkoutDetails = Schemas['WorkoutDetailsRequest'];
export type BreakReason = Schemas['BreakReason'];
export type ReplaceReason = Schemas['ReplaceReason'];
export type Replacement = Schemas['ReplacementData'];
export type HistoryItem = Schemas['HistoryItemData'];
export type PlannedWorkout = Schemas['PlannedWorkoutData'];
export type Settings = Schemas['SettingsResponse'];
export type SettingsData = Schemas['SettingsData'];
export type Profile = Schemas['ProfileResponse'];
export type CoachSettings = Schemas['CoachSettingsData'];
export type MuscleGroup = Schemas['MuscleGroup'];
export type ProgressOverview = Schemas['ProgressResponse'];
export type MuscleProgress = Schemas['MuscleProgressResponse'];
export type HistoryInsights = Schemas['HistoryInsightsResponse'];
export type ExerciseGraph = Schemas['GraphResponse'];
export type GraphPoint = Schemas['GraphPointResponse'];
export type MuscleTrend = Schemas['MuscleTrendResponse'];
export type ExerciseProgress = Schemas['ExerciseProgressResponse'];
export type Why = Schemas['WhyResponse'];
export type ReserveMode = Schemas['ReserveMode'];
export type Area = Schemas['Area'];
export type TemplatePreview = Schemas['TemplatePreviewResponse'];
export type CatalogProgram = Schemas['CatalogProgramResponse'];
export type Limit = Schemas['LimitData'];
export type ProfileData = Schemas['ProfileData'];

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number) {
    super(`API request failed with status ${status}`);
    this.status = status;
  }
}

async function request<T>(
  method: string,
  path: string,
  body?: unknown,
  notice?: Notice,
): Promise<T> {
  const response = await fetch(`/api${path}`, {
    method,
    headers: {
      'X-Init-Data': window.Telegram?.WebApp.initData ?? '',
      'X-Language': getLanguage(),
      'X-Unit': getUnit(),
      ...(body === undefined ? {} : { 'Content-Type': 'application/json' }),
    },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!response.ok) {
    throw new ApiError(response.status);
  }
  const result = (response.status === 204 ? undefined : await response.json()) as T;
  if (notice) notify(notice);
  return result;
}

export const createShare = (image: string) =>
  request<{ path: string }>('POST', '/shares', { image });

export const getHistoryInsights = () => request<HistoryInsights | null>('GET', '/progress/history');

export const getMe = () => request<User>('GET', '/me');

export type Consent = Schemas['ConsentData'];

export const acceptConsent = (consent: Consent) => request<void>('POST', '/me/consent', consent);

export function searchExercises(q: string, muscle: Muscle | '', equipment: Equipment | '') {
  const params = new URLSearchParams();
  if (q) params.set('q', q);
  if (muscle) params.set('muscle', muscle);
  if (equipment) params.set('equipment', equipment);
  return request<ExerciseSummary[]>('GET', `/exercises?${params}`);
}

export const getExercise = (id: number, today: string) =>
  request<Exercise>('GET', `/exercises/${id}?today=${today}`);

export const getExerciseGraph = (id: number) =>
  request<ExerciseGraph>('GET', `/exercises/${id}/graph`);

export const getWhy = (id: number, today: string, scope: Scope = 'stage') =>
  request<Why>('GET', `/exercises/${id}/why?today=${today}&scope=${scope}`);

export const getMuscleProgress = (today: string) =>
  request<MuscleProgress>('GET', `/progress/muscles?today=${today}`);

export const getProgress = (today: string, scope: Scope = 'stage') =>
  request<ProgressOverview>('GET', `/progress?today=${today}&scope=${scope}`);

export const createExercise = (data: ExerciseRequest) =>
  request<{ id: number }>('POST', '/exercises', data, 'saved');

export const updateExercise = (id: number, data: ExerciseRequest) =>
  request<void>('PUT', `/exercises/${id}`, data, 'saved');

export const deleteExercise = (id: number) =>
  request<void>('DELETE', `/exercises/${id}`, undefined, 'deleted');

export async function setExerciseImage(id: number, image: Blob | null) {
  const response = await fetch(`/api/exercises/${id}/image`, {
    method: image ? 'PUT' : 'DELETE',
    headers: {
      'X-Init-Data': window.Telegram?.WebApp.initData ?? '',
      ...(image ? { 'Content-Type': 'image/jpeg' } : {}),
    },
    body: image ?? undefined,
  });
  if (!response.ok) throw new ApiError(response.status);
}

export const setPlannedSets = (id: number, sets: number, reps?: number) =>
  request<void>('PUT', `/exercises/${id}/planned-sets`, { sets, reps: reps ?? null }, 'saved');

export const keepRange = (id: number) =>
  request<void>('PUT', `/exercises/${id}/range-kept`, undefined, 'saved');

export const saveExerciseSettings = (id: number, data: ExerciseSettings) =>
  request<void>('PUT', `/exercises/${id}/settings`, data, 'saved');

/** "As before" for one exercise (false), or even targets again. */
export const setExerciseEvenTargets = (id: number, on: boolean) =>
  request<void>('PUT', `/exercises/${id}/even-targets`, { on }, 'saved');

export const getPendingImport = () => request<ImportPreview | null>('GET', '/imports/pending');

export const uploadImport = (filename: string, content: string) =>
  request<ImportPreview>('POST', '/imports', { filename, content });

export const applyImport = (id: number, choices: ImportChoice[]) =>
  request<ImportReport>('POST', `/imports/${id}/apply`, { choices });

export const listPrograms = () => request<ProgramSummary[]>('GET', '/programs');

export const getTemplatePreview = () => request<TemplatePreview>('GET', '/templates/preview');

export const createFromTemplate = () => request<Program>('POST', '/programs/from-template');

/** The ready programs, the best fit first; `days` stands in for the answer of the profile. */
export const getCatalog = (days?: number) =>
  request<CatalogProgram[]>(
    'GET',
    days ? `/templates/catalog?days_per_week=${days}` : '/templates/catalog',
  );

export const createFromCatalog = (id: string) =>
  request<Program>('POST', `/programs/from-catalog/${id}`);

export const getProgramDefaults = () => request<ProgramDefaults>('GET', '/programs/defaults');

export const getProgram = (id: number) => request<Program>('GET', `/programs/${id}`);

export const getImprovement = (id: number) =>
  request<Improvement>('GET', `/programs/${id}/improvement`);

export const previewImprovement = (id: number, body: ImproveRequest) =>
  request<ImprovePreview>('POST', `/programs/${id}/improvement/preview`, body);

export const applyImprovement = (id: number, body: ImproveRequest) =>
  request<Program>('POST', `/programs/${id}/improvement`, body, 'saved');

export const getProgramAnalysis = (id: number) =>
  request<ProgramAnalysis>('GET', `/programs/${id}/analysis`);

export const saveProgram = (id: number | null, data: ProgramRequest) =>
  id === null
    ? request<Program>('POST', '/programs', data, 'saved')
    : request<Program>('PUT', `/programs/${id}`, data, 'saved');

export const activateProgram = (id: number) =>
  request<void>('POST', `/programs/${id}/activate`, undefined, 'programActivated');

export const deleteProgram = (id: number) =>
  request<void>('DELETE', `/programs/${id}`, undefined, 'deleted');

export function getToday(
  today: string,
  dayId: number | null,
  reason: BreakReason | null,
  minutes: number | null = null,
) {
  const params = new URLSearchParams({ today });
  if (dayId !== null) params.set('day_id', `${dayId}`);
  if (reason !== null) params.set('break_reason', reason);
  if (minutes !== null) params.set('minutes', `${minutes}`);
  return request<Today>('GET', `/today?${params}`);
}

export const getPlan = (start: string, end: string) =>
  request<PlannedWorkout[]>('GET', `/plan?start=${start}&end=${end}`);
export const changePlan = (change: Schemas['PlanChangeRequest']) =>
  request<void>('PUT', '/plan', change);

export type LightWeek = Schemas['LightWeekData'];
export type LightWeekChoice = Schemas['LightWeekChoice'];

export const chooseLightWeek = (choice: LightWeekChoice, today: string) =>
  request<void>('PUT', '/light-week', { choice, today });

export const getHistory = () => request<HistoryItem[]>('GET', '/history');

export const getCurrentWorkout = () => request<Workout | null>('GET', '/workouts/current');

export const startWorkout = (
  today: string,
  dayId: number | null,
  reason: BreakReason | null,
  minutes: number | null = null,
) => request<Workout>('POST', '/workouts', { today, day_id: dayId, break_reason: reason, minutes });

export const restoreExercise = (id: number, exerciseId: number) =>
  request<Workout>(
    'POST',
    `/workouts/${id}/exercises/restore`,
    { exercise_id: exerciseId },
    'exerciseRestored',
  );

export const getWorkout = (id: number) => request<Workout>('GET', `/workouts/${id}`);

export type ProgressChange = Schemas['ProgressChangeResponse'];

export const getProgressChanges = (id: number) =>
  request<ProgressChange[]>('GET', `/workouts/${id}/progress-changes`);

export const saveWorkoutDetails = (id: number, data: WorkoutDetails) =>
  request<Workout>('PUT', `/workouts/${id}`, data);

export const finishWorkout = (id: number) =>
  request<Workout | null>('POST', `/workouts/${id}/finish`);

export const deleteWorkout = (id: number) =>
  request<void>('DELETE', `/workouts/${id}`, undefined, 'deleted');

export const addWorkoutExercise = (id: number, exerciseId: number) =>
  request<Workout>(
    'POST',
    `/workouts/${id}/exercises`,
    { exercise_id: exerciseId },
    'exerciseAdded',
  );

export const reorderWorkout = (id: number, ids: number[]) =>
  request<Workout>('PUT', `/workouts/${id}/order`, { ids });

export type Hardship = Schemas['Hardship'];

export const removeWorkoutExercise = (id: number, itemId: number, reason?: Hardship) =>
  request<Workout>(
    'DELETE',
    `/workouts/${id}/exercises/${itemId}${reason ? `?reason=${reason}` : ''}`,
    undefined,
    'exerciseRemoved',
  );

/** Remembers why today is hard; `sets` is the new number of working sets. */
export const easeWorkoutExercise = (id: number, itemId: number, reason: Hardship, sets?: number) =>
  request<Workout>('PUT', `/workouts/${id}/exercises/${itemId}/hardship`, { reason, sets });

/** The warm-up of an exercise: kept for the program too; null is the full one. */
export const setWarmup = (id: number, itemId: number, mode: Warmup | null) =>
  request<Workout>('PUT', `/workouts/${id}/exercises/${itemId}/warmup`, { mode });

export const getReplacements = (id: number, itemId: number, equipment?: string) =>
  request<Replacement[]>(
    'GET',
    `/workouts/${id}/exercises/${itemId}/replacements${equipment ? `?equipment=${equipment}` : ''}`,
  );

export const setSuperset = (id: number, itemId: number, withNext: boolean) =>
  request<Workout>('PATCH', `/workouts/${id}/exercises/${itemId}`, {
    superset_with_next: withNext,
  });

export const replaceWorkoutExercise = (
  id: number,
  itemId: number,
  exerciseId: number,
  reason: ReplaceReason,
) =>
  request<Workout>(
    'POST',
    `/workouts/${id}/exercises/${itemId}/replace`,
    { exercise_id: exerciseId, reason },
    'exerciseReplaced',
  );

/** A bad connection must not lose a set: the same key makes repeating safe. */
export async function addSet(id: number, itemId: number, data: NewSet, pauseMs = 1000) {
  for (let attempt = 1; ; attempt += 1) {
    try {
      return await request<Workout>('POST', `/workouts/${id}/exercises/${itemId}/sets`, data);
    } catch (error) {
      const refused = error instanceof ApiError && error.status < 500;
      if (refused || attempt === 3) throw error;
      await new Promise((resolve) => setTimeout(resolve, attempt * pauseMs));
    }
  }
}

export const updateSet = (id: number, setId: number, data: SetValues) =>
  request<Workout>('PUT', `/workouts/${id}/sets/${setId}`, data);

export const deleteSet = (id: number, setId: number) =>
  request<Workout | null>('DELETE', `/workouts/${id}/sets/${setId}`, undefined, 'setDeleted');

export const reorderSets = (id: number, itemId: number, ids: number[]) =>
  request<Workout>('PUT', `/workouts/${id}/exercises/${itemId}/sets/order`, { ids });

export const restMore = (id: number, itemId: number) =>
  request<Workout>('POST', `/workouts/${id}/exercises/${itemId}/rest-more`);

export const adjustRest = (delta: number) => request<void>('POST', '/rest/adjust', { delta });

export const skipRest = () => request<void>('POST', '/rest/skip');

export const restSeen = () => request<void>('POST', '/rest/seen');

export const getSettings = () => request<Settings>('GET', '/settings');

export const saveSettings = (data: SettingsData) => request<void>('PUT', '/settings', data);

export const getCoachSettings = () => request<CoachSettings>('GET', '/coach-settings');

export const saveCoachSettings = (data: CoachSettings) =>
  request<void>('PUT', '/coach-settings', data);

export const getProfile = () => request<Profile>('GET', '/profile');

export const saveProfile = (data: ProfileData) => request<void>('PUT', '/profile', data);

export type FeedbackKind = Schemas['FeedbackKind'];
export type AdminOverview = Schemas['AdminOverviewResponse'];

export const sendFeedback = (kind: FeedbackKind, text: string, appVersion: string) =>
  request<void>('POST', '/me/feedback', { kind, text, app_version: appVersion });

export type BodyWeight = Schemas['BodyWeightData'];

export const getBodyWeights = () => request<BodyWeight[]>('GET', '/me/weights');

export const addBodyWeight = (kg: number, today: string) =>
  request<BodyWeight[]>('POST', '/me/weights', { kg, today });

export const deleteBodyWeight = (id: number) =>
  request<BodyWeight[]>('DELETE', `/me/weights/${id}`);

export const deleteAccount = () => request<void>('DELETE', '/me');

export const getAdminOverview = () => request<AdminOverview>('GET', '/admin/overview');

/** The admin's own switch: even targets are on trial. */
export const setTrialEvenTargets = (on: boolean) =>
  request<void>('PUT', '/admin/even-targets', { on });

export type Warmup = Schemas['WarmupMode'];

export type AdminStats = Schemas['AdminStatsResponse'];
export type AdminPerson = Schemas['PersonData'];
export type AdminPersonDetail = Schemas['PersonDetailResponse'];
export type AdminAccessRequest = Schemas['AccessRequestData'];
export type AdminSurvey = Schemas['SurveyResponse'];
export type StartPath = Schemas['PathResponse'];
export type PathStepId = Schemas['StepId'];
export type PathMilestone = Schemas['Milestone'];

export const getAdminStats = (days: number, withoutMe: boolean) =>
  request<AdminStats>('GET', `/admin/stats?days=${days}&without_me=${withoutMe}`);

export const getAdminPeople = (withoutMe: boolean) =>
  request<AdminPerson[]>('GET', `/admin/people?without_me=${withoutMe}`);

export const getAdminPerson = (id: number) =>
  request<AdminPersonDetail>('GET', `/admin/people/${id}`);

export const getAdminSurvey = (withoutMe: boolean) =>
  request<AdminSurvey>('GET', `/admin/survey?without_me=${withoutMe}`);

export const getStartPath = (day: string) =>
  request<StartPath | null>('GET', `/me/path?today=${day}`);

export const skipPathStep = (step: PathStepId) => request<void>('POST', '/me/path/skip', { step });

export const unskipPathStep = (step: PathStepId) =>
  request<void>('POST', '/me/path/unskip', { step });

export const hideStartPath = () => request<void>('POST', '/me/path/hide');

export const startFromZero = () => request<void>('POST', '/me/path/history-none');

export const setPathIcon = (state: 'added' | 'can' | 'unsupported') =>
  request<void>('POST', '/me/path/icon', { state });

export const ackStartPath = (news: PathStepId[], celebrated: PathMilestone[]) =>
  request<void>('POST', '/me/path/ack', { news, celebrated });

export const getAdminAccessRequests = () =>
  request<AdminAccessRequest[]>('GET', '/admin/access-requests');

export const sendEvent = (name: string, detail?: string) =>
  request<void>('POST', '/me/events', { name, detail });

export const exportData = () => request<void>('POST', '/export');

export const reportPain = (data: Schemas['NewLimitRequest']) =>
  request<void>('POST', '/limits', data);

export const getLimits = () => request<Schemas['LimitData'][]>('GET', '/limits');

export const answerLimit = (id: number, answer: 'gone' | 'still', today: string) =>
  request<void>('POST', `/limits/${id}/answer`, { answer, today });

export const stopExercise = (id: number, itemId: number, reason?: Hardship) =>
  request<Workout>(
    'POST',
    `/workouts/${id}/exercises/${itemId}/stop${reason ? `?reason=${reason}` : ''}`,
    undefined,
    'exerciseStopped',
  );
