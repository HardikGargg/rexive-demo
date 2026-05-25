import { apiFetch } from './api';
import type { Fellowship, FellowshipCategory, EligibilityLevel } from '../types';

export type { Fellowship, FellowshipCategory, EligibilityLevel };
export type FellowshipSort = 'deadline_soonest' | 'name_az';

export interface FellowshipFilters {
  q?: string;
  category?: FellowshipCategory | '';
  country?: string;
  rolling?: boolean | null;
  hide_expired?: boolean;
  sort?: FellowshipSort;
  limit?: number;
  offset?: number;
}

function buildQuery(params: Record<string, unknown>): string {
  const qs = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value === null || value === undefined) continue;
    if (Array.isArray(value)) {
      value.forEach(v => qs.append(key, String(v)));
    } else {
      qs.set(key, String(value));
    }
  }
  return qs.toString() ? `?${qs.toString()}` : '';
}

export const fetchFellowships = async (filters: FellowshipFilters = {}): Promise<Fellowship[]> => {
  const qs = buildQuery({
    q:            filters.q,
    category:     filters.category,
    country:      filters.country,
    rolling:      filters.rolling,
    hide_expired: filters.hide_expired,
    sort:         filters.sort ?? 'deadline_soonest',
    limit:        filters.limit ?? 100,
    offset:       filters.offset ?? 0,
  });
  const res = await apiFetch(`/api/v1/fellowships${qs}`);
  if (!res.ok) throw new Error('Failed to fetch fellowships');
  return res.json();
};

export const fetchFellowshipDetail = async (id: string): Promise<Fellowship> => {
  const res = await apiFetch(`/api/v1/fellowships/${id}`);
  if (!res.ok) throw new Error('Fellowship not found');
  return res.json();
};

export const fetchFollowedFellowships = async (userId: number): Promise<Fellowship[]> => {
  const res = await apiFetch(`/api/v1/fellowships/followed/${userId}`);
  if (!res.ok) return [];
  return res.json();
};

export const toggleFollowFellowship = async (
  fellowshipId: string,
  userId: number,
): Promise<{ action: 'followed' | 'unfollowed'; fellowship_id: string }> => {
  const res = await apiFetch(`/api/v1/fellowships/${fellowshipId}/follow`, {
    method: 'POST',
    body: JSON.stringify({ user_id: userId }),
  });
  if (!res.ok) throw new Error('Follow toggle failed');
  return res.json();
};

export const ALL_CATEGORIES: FellowshipCategory[] = [
  'Fellowship', 'Grant', 'Travel Grant', 'Award', 'Scholarship',
];

export const ALL_COUNTRIES = [
  'US', 'UK', 'India', 'Germany', 'Canada', 'Australia', 'International',
];

export const countryFlag = (c: string): string => {
  const flags: Record<string, string> = {
    US: '🇺🇸', UK: '🇬🇧', India: '🇮🇳', Germany: '🇩🇪',
    Canada: '🇨🇦', Australia: '🇦🇺', International: '🌍',
  };
  return flags[c] ?? '🌐';
};
