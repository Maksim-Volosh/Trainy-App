import type { components } from './schema';

export type User = components['schemas']['UserResponse'];

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number) {
    super(`API request failed with status ${status}`);
    this.status = status;
  }
}

async function get<T>(path: string): Promise<T> {
  const response = await fetch(`/api${path}`, {
    headers: { 'X-Init-Data': window.Telegram?.WebApp.initData ?? '' },
  });
  if (!response.ok) {
    throw new ApiError(response.status);
  }
  return (await response.json()) as T;
}

export const getMe = () => get<User>('/me');
