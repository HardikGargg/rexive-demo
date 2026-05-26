import { apiFetch } from './api';
import type { DiscoverItem } from '../types';

export const fetchForYou = async (limit = 40, minSimilarity = 0.15): Promise<DiscoverItem[]> => {
  const res = await apiFetch(`/api/v1/discover/for-you?limit=${limit}&min_similarity=${minSimilarity}`);
  if (!res.ok) return [];
  return res.json();
};

export const fetchClosingSoon = async (days = 30): Promise<DiscoverItem[]> => {
  const res = await apiFetch(`/api/v1/discover/closing-soon?days=${days}`);
  if (!res.ok) return [];
  return res.json();
};

export const fetchRecommendedVenues = async (limit = 12, minSimilarity = 0.15): Promise<DiscoverItem[]> => {
  const res = await apiFetch(`/api/v1/discover/venues?limit=${limit}&min_similarity=${minSimilarity}`);
  if (!res.ok) return [];
  return res.json();
};

export const fetchRecommendedFellowships = async (limit = 12, minSimilarity = 0.15): Promise<DiscoverItem[]> => {
  const res = await apiFetch(`/api/v1/discover/fellowships?limit=${limit}&min_similarity=${minSimilarity}`);
  if (!res.ok) return [];
  return res.json();
};
