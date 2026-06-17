import { apiFetch } from './api';
import type { TaxonomyDomain, TaxonomyLabel } from '../types';

/** Fetch the full taxonomy tree (domains → labels) from the API. */
export async function getTaxonomyTree(): Promise<TaxonomyDomain[]> {
  const res = await apiFetch('/api/v1/taxonomy/tree');
  if (!res.ok) throw new Error('Failed to load taxonomy');
  return res.json();
}

/** Fetch the authenticated user's currently selected taxonomy label slugs. */
export async function getUserInterests(): Promise<TaxonomyLabel[]> {
  const res = await apiFetch('/api/v1/taxonomy/interests');
  if (!res.ok) throw new Error('Failed to load user interests');
  return res.json();
}

/** Replace the authenticated user's taxonomy interests with the given slugs. */
export async function updateUserInterests(label_slugs: string[]): Promise<void> {
  const res = await apiFetch('/api/v1/taxonomy/interests', {
    method: 'PUT',
    body: JSON.stringify({ label_slugs }),
  });
  if (!res.ok) throw new Error('Failed to update interests');
}
