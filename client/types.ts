// ─── Taxonomy ─────────────────────────────────────────────────────────────────

export interface TaxonomyLabel {
  id: number;
  domain_id: number;
  slug: string;        // e.g. 'cs.ai', 'math.algebra'
  short_code: string;  // e.g. 'AI', 'CV'
  label: string;       // e.g. 'Artificial Intelligence'
  sort_order: number;
}

export interface TaxonomyDomain {
  id: number;
  slug: string;       // e.g. 'cs', 'math', 'econ'
  label: string;      // e.g. 'Computer Science'
  icon?: string;      // optional emoji
  sort_order: number;
  labels?: TaxonomyLabel[];  // populated by /taxonomy/tree
}

// ─── User ─────────────────────────────────────────────────────────────────────

export type UserRole = 'Student' | 'Researcher' | 'Professor' | 'Engineer' | 'UG_Student';

export interface RexiveUser {
  user_id: number;
  firebase_uid: string;
  email: string;
  name: string;
  avatar_url: string | null;
  role: UserRole;
  needs_onboarding: boolean;
}

export interface UserProfile {
  user_id: number;
  academic_background: string;
  current_research_problem: string;
  research_interests: string;
  bio: string;
  has_vector: boolean;
}

// ─── Venues ───────────────────────────────────────────────────────────────────

export interface VenueEvent {
  id: string;
  venue_id: string;
  year: number;
  submission_deadline: string | null;
  notification_date: string | null;
  conference_date: string | null;
  location: string | null;
}

export interface ResearchArea {
  id: number;
  slug: string;
  label: string;
  sort_order: number;
}

export interface Venue {
  id: string;
  type: 'conference' | 'journal';
  acronym: string;
  full_name: string;
  core_rank: string | null;
  ccf_tier: string | null;
  h_index: number | null;
  field: string | null;
  website: string | null;
  dblp_key: string | null;
  openalex_id: string | null;
  accepts_submissions_year_round: boolean;
  area_slugs?: string[];
  open_submission?: boolean;
  next_deadline?: string | null;
  next_event_year?: number | null;
  next_location?: string | null;
  notification_date?: string | null;
  conference_date?: string | null;
  events?: VenueEvent[];
  next_event?: VenueEvent | null;
  research_areas?: ResearchArea[];
  papers?: VenuePaper[];
  papers_total?: number;
  has_new_papers?: boolean;
  has_deadline_update?: boolean;
  last_update_at?: string | null;
  recent_updates?: VenueUpdate[];
  is_following?: boolean;
}

export interface VenueUpdate {
  id: number;
  field: string;
  old_value: string | null;
  new_value: string | null;
  source: string | null;
  year: number | null;
  logged_at: string;
}

export interface VenuePaper {
  paper_id: number;
  title: string;
  abstract: string;
  category: string | null;
  pdf_link: string | null;
  doi_link: string | null;
  citation_count: number | null;
  publication_date: string | null;
  created_at: string;
  proceedings_year: number | null;
  ingestion_source: string | null;
  pub_year: number | null;
}

export interface VenuePapersPage {
  items: VenuePaper[];
  total: number;
  page: number;
  page_size: number;
  has_more: boolean;
}

export type VenueSort = 'acronym' | 'tier' | 'deadline_soonest' | 'recently_updated';
export type PaperSort = 'pub_date_desc' | 'pub_date_asc' | 'citations_desc' | 'created_desc';

export interface VenueFilters {
  type?: 'conference' | 'journal' | null;
  core_tier?: string[];
  area_slug?: string[];
  q?: string;
  open_submission?: boolean | null;
  sort?: VenueSort;
  limit?: number;
  offset?: number;
}

// ─── Fellowships ──────────────────────────────────────────────────────────────

export type FellowshipCategory = 'Fellowship' | 'Grant' | 'Travel Grant' | 'Award' | 'Scholarship';
export type EligibilityLevel = 'Undergraduate' | 'Graduate' | 'PhD' | 'Postdoc' | 'Early Career' | 'Faculty' | 'All Levels';

export interface Fellowship {
  id: string;
  name: string;
  category: FellowshipCategory;
  ecosystem: string;
  domain: string;
  eligibility_type: string;
  funder: string;
  country: string;
  amount: string;
  application_open_date: string;
  application_close_date: string;
  application_window_notes: string;
  deadline: string | null;
  rolling_deadline: boolean;
  featured: boolean;
  india_eligible: string;
  description: string;
  website: string;
  apply_url: string;
  application_type: string;
  date_confidence: string;
  refresh_strategy: string;
  is_following?: boolean;
}

export interface FellowshipFilters {
  q?: string;
  category?: FellowshipCategory | '';
  eligibility?: EligibilityLevel[];
  country?: string;
  rolling?: boolean | null;
  hide_expired?: boolean;
  sort?: 'deadline_soonest' | 'name_az';
  limit?: number;
  offset?: number;
}

// ─── Discover ─────────────────────────────────────────────────────────────────

export type MatchTier = 'excellent' | 'good' | 'moderate';

export interface DiscoverItem {
  item_type: 'fellowship' | 'venue_conference' | 'venue_journal';
  item_id: string;
  title: string;
  subtitle: string;
  similarity: number;
  label_score?: number;   // taxonomy overlap score from hybrid RPC
  combined?: number;      // blended score (similarity + label_score)
  deadline: string | null;
  url: string;
  meta: Record<string, unknown>;
  match_tier?: MatchTier;
  reason?: string;
}

/** Classify a 0–1 similarity score into a display tier. */
export const getMatchTier = (similarity: number): MatchTier => {
  if (similarity >= 0.70) return 'excellent';
  if (similarity >= 0.40) return 'good';
  return 'moderate';
};

/** Derive a one-line "why matched" snippet from a DiscoverItem's meta. */
export const getMatchReason = (item: DiscoverItem): string => {
  const meta = item.meta ?? {};
  if (item.item_type === 'fellowship') {
    return [meta.domain, meta.category].filter(Boolean).join(' · ') as string;
  }
  return [meta.field, meta.tier ? `CORE ${meta.tier}` : null].filter(Boolean).join(' · ') as string;
};

// ─── Notifications ────────────────────────────────────────────────────────────

export interface Notification {
  notification_id: number;
  user_id: number;
  message: string;
  type: string;
  is_read: boolean;
  created_at: string;
}
