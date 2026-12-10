import type { components } from './schema';

type Schemas = components['schemas'];

export type User = Schemas['UserResponse'];
export type ExerciseSummary = Schemas['ExerciseSummaryResponse'];
export type Exercise = Schemas['ExerciseResponse'];
export type ExerciseRequest = Schemas['ExerciseRequest'];
export type ExerciseSettings = Schemas['ExerciseSettingsData'];
export type Muscle = Schemas['Muscle'];
export type Equipment = Schemas['Equipment'];
export type MovementType = Schemas['MovementType'];
export type WeightType = Schemas['WeightType'];
export type History = Schemas['HistoryData'];
export type Suggestion = Schemas['SuggestionData'];
export type Program = Schemas['ProgramResponse'];
export type ProgramRequest = Schemas['ProgramRequest'];
export type ProgramSummary = Schemas['ProgramSummaryResponse'];
export type ProgramDefaults = Schemas['ProgramDefaultsResponse'];
export type Schedule = Schemas['Schedule'];
export type Scheme = Schemas['Scheme'];
export type ImportPreview = Schemas['ImportPreviewResponse'];
export type ImportReport = Schemas['ImportReportResponse'];
export type ImportChoice = Schemas['ChoiceData'];

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number) {
    super(`API request failed with status ${status}`);
    this.status = status;
  }
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const response = await fetch(`/api${path}`, {
    method,
    headers: {
      'X-Init-Data': window.Telegram?.WebApp.initData ?? '',
      ...(body === undefined ? {} : { 'Content-Type': 'application/json' }),
    },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!response.ok) {
    throw new ApiError(response.status);
  }
  return (response.status === 204 ? undefined : await response.json()) as T;
}

export const getMe = () => request<User>('GET', '/me');

export function searchExercises(q: string, muscle: Muscle | '', equipment: Equipment | '') {
  const params = new URLSearchParams();
  if (q) params.set('q', q);
  if (muscle) params.set('muscle', muscle);
  if (equipment) params.set('equipment', equipment);
  return request<ExerciseSummary[]>('GET', `/exercises?${params}`);
}

export const getExercise = (id: number, today: string) =>
  request<Exercise>('GET', `/exercises/${id}?today=${today}`);

export const createExercise = (data: ExerciseRequest) =>
  request<{ id: number }>('POST', '/exercises', data);

export const updateExercise = (id: number, data: ExerciseRequest) =>
  request<void>('PUT', `/exercises/${id}`, data);

export const deleteExercise = (id: number) => request<void>('DELETE', `/exercises/${id}`);

export const saveExerciseSettings = (id: number, data: ExerciseSettings) =>
  request<void>('PUT', `/exercises/${id}/settings`, data);

export const getPendingImport = () => request<ImportPreview | null>('GET', '/imports/pending');

export const uploadImport = (filename: string, content: string) =>
  request<ImportPreview>('POST', '/imports', { filename, content });

export const applyImport = (id: number, choices: ImportChoice[]) =>
  request<ImportReport>('POST', `/imports/${id}/apply`, { choices });

export const listPrograms = () => request<ProgramSummary[]>('GET', '/programs');

export const getProgramDefaults = () => request<ProgramDefaults>('GET', '/programs/defaults');

export const getProgram = (id: number) => request<Program>('GET', `/programs/${id}`);

export const saveProgram = (id: number | null, data: ProgramRequest) =>
  id === null
    ? request<Program>('POST', '/programs', data)
    : request<Program>('PUT', `/programs/${id}`, data);

export const activateProgram = (id: number) => request<void>('POST', `/programs/${id}/activate`);

export const deleteProgram = (id: number) => request<void>('DELETE', `/programs/${id}`);
