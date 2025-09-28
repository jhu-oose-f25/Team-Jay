export type CategorySlug = 'music'|'arts'|'volunteering'|'tech'|'social'|'outdoors';

export interface Venue {
  name: string;
  address?: string;
  lat?: number;
  lng?: number;
}

export interface EventItem {
  id: string;
  title: string;
  startAt: string; // ISO
  endAt?: string;
  categorySlugs: CategorySlug[];
  popularity?: number;
  venue: Venue;
  thumbnailUrl?: string | null;
  organizerName?: string;
  why?: string;
}

export interface EventsResponse {
  items: EventItem[];
  page: number;
  pageSize: number;
  hasNextPage: boolean;
  nextPage?: number;
}

export type DatePreset = 'all' | 'today' | 'weekend' | 'next7';

export interface FilterParams {
  datePreset: DatePreset;
  categories: CategorySlug[];
  distance: 5 | 10 | 25 | 50 | null;
  coords: { lat: number; lng: number } | null;
  page: number;
}
