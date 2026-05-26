import { apiFetch } from './api';
import type { Venue, ResearchArea, VenueFilters, VenuePapersPage, VenueEvent, VenueUpdate } from '../types';

export type { Venue, ResearchArea, VenueFilters, VenuePapersPage, VenueEvent, VenueUpdate };
export type VenueSort = 'acronym' | 'tier' | 'deadline_soonest' | 'recently_updated';
export type PaperSort = 'pub_date_desc' | 'pub_date_asc' | 'citations_desc' | 'created_desc';

export interface VenuePaperFilters {
  year_from?: number | null;
  year_to?: number | null;
  proceedings_year?: number | null;
  sort?: PaperSort;
  page?: number;
  page_size?: number;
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

export const fetchAllVenues = async (filters: VenueFilters = {}): Promise<Venue[]> => {
  const qs = buildQuery({
    type:            filters.type,
    core_tier:       filters.core_tier,
    area_slug:       filters.area_slug,
    q:               filters.q,
    open_submission: filters.open_submission,
    sort:            filters.sort ?? 'acronym',
    limit:           filters.limit ?? 100,
    offset:          filters.offset ?? 0,
  });
  const res = await apiFetch(`/api/v1/venues${qs}`);
  if (!res.ok) throw new Error('Failed to fetch venues');
  return res.json();
};

export const fetchResearchAreas = async (): Promise<ResearchArea[]> => {
  const res = await apiFetch('/api/v1/venues/areas');
  if (!res.ok) throw new Error('Failed to fetch research areas');
  return res.json();
};

export const fetchFollowedVenues = async (userId: number): Promise<Venue[]> => {
  const res = await apiFetch(`/api/v1/venues/followed/${userId}`);
  if (!res.ok) return [];
  return res.json();
};

export const fetchVenueDetail = async (venueId: string, userId?: number): Promise<Venue> => {
  const qs = userId ? `?user_id=${userId}` : '';
  const res = await apiFetch(`/api/v1/venues/${venueId}${qs}`);
  if (!res.ok) throw new Error('Venue not found');
  return res.json();
};

export const fetchVenuePapers = async (
  venueId: string,
  filters: VenuePaperFilters = {},
): Promise<VenuePapersPage> => {
  const qs = buildQuery({
    year_from:        filters.year_from,
    year_to:          filters.year_to,
    proceedings_year: filters.proceedings_year,
    sort:             filters.sort ?? 'pub_date_desc',
    page:             filters.page ?? 1,
    page_size:        filters.page_size ?? 20,
  });
  const res = await apiFetch(`/api/v1/venues/${venueId}/papers${qs}`);
  if (!res.ok) return { items: [], total: 0, page: 1, page_size: 20, has_more: false };
  return res.json();
};

export const fetchVenuePaperYears = async (venueId: string): Promise<number[]> => {
  const res = await apiFetch(`/api/v1/venues/${venueId}/papers/years`);
  if (!res.ok) return [];
  return res.json();
};

export const fetchVenueRelatedPapers = async (venueId: string, limit = 15) => {
  const res = await apiFetch(`/api/v1/venues/${venueId}/related-papers?limit=${limit}`);
  if (!res.ok) return [];
  return res.json();
};

export const fetchVenueUpdates = async (
  venueId: string,
  since?: string,
  limit = 20,
): Promise<VenueUpdate[]> => {
  const qs = new URLSearchParams();
  if (since) qs.set('since', since);
  qs.set('limit', String(limit));
  const res = await apiFetch(`/api/v1/venues/${venueId}/updates?${qs.toString()}`);
  if (!res.ok) return [];
  return res.json();
};

export const toggleFollowVenue = async (
  venueId: string,
  userId: number,
): Promise<{ action: 'followed' | 'unfollowed'; venue_id: string }> => {
  const res = await apiFetch(`/api/v1/venues/${venueId}/follow`, {
    method: 'POST',
    body: JSON.stringify({ user_id: userId }),
  });
  if (!res.ok) throw new Error('Follow toggle failed');
  return res.json();
};
