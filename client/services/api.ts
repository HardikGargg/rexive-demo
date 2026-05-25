import { auth } from '../firebase';

export const API_BASE = import.meta.env.VITE_API_URL ?? 'http://localhost:8000';

/** Returns Authorization header with current Firebase ID token, or empty object. */
async function authHeader(): Promise<Record<string, string>> {
  const user = auth.currentUser;
  if (!user) return {};
  const token = await user.getIdToken();
  return { Authorization: `Bearer ${token}` };
}

export async function apiFetch(path: string, init: RequestInit = {}): Promise<Response> {
  const headers = {
    'Content-Type': 'application/json',
    ...(await authHeader()),
    ...(init.headers as Record<string, string> ?? {}),
  };
  return fetch(`${API_BASE}${path}`, { ...init, headers });
}
