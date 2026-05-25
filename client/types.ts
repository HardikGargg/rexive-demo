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
  is_following?: boolean;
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

export type VenueSort = 'acronym' | 'tier' | 'deadline_soonest';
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

export interface DiscoverItem {
  item_type: 'fellowship' | 'venue_conference' | 'venue_journal';
  item_id: string;
  title: string;
  subtitle: string;
  similarity: number;
  deadline: string | null;
  url: string;
  meta: Record<string, unknown>;
}

// ─── Notifications ────────────────────────────────────────────────────────────

export interface Notification {
  notification_id: number;
  user_id: number;
  message: string;
  type: string;
  is_read: boolean;
  created_at: string;
}
