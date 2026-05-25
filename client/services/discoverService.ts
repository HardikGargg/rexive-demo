import { apiFetch } from './api';
import type { DiscoverItem } from '../types';

export const fetchForYou = async (limit = 20): Promise<DiscoverItem[]> => {
  const res = await apiFetch(`/api/v1/discover/for-you?limit=${limit}`);
  if (!res.ok) return [];
  return res.json();
};

export const fetchClosingSoon = async (days = 30): Promise<DiscoverItem[]> => {
  const res = await apiFetch(`/api/v1/discover/closing-soon?days=${days}`);
  if (!res.ok) return [];
  return res.json();
};
