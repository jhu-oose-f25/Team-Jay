import { EventItem } from '@/types/event';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export interface ApiEvent {
  id: string;
  title: string;
  start_at: string;
  end_at: string;
  url?: string;
  category?: string;
  venue_name?: string;
  city?: string;
  state?: string;
  distance_mi?: number;
  score: number;
}

export interface ApiEventsResponse {
  items: ApiEvent[];
  total: number;
}

// Convert API event to frontend EventItem format
function convertApiEventToEventItem(apiEvent: ApiEvent): EventItem {
  return {
    id: apiEvent.id,
    title: apiEvent.title,
    startAt: apiEvent.start_at,
    endAt: apiEvent.end_at,
    venueName: apiEvent.venue_name || 'Unknown Venue',
    addressShort: apiEvent.city,
    city: apiEvent.city,
    distanceMiles: apiEvent.distance_mi,
    categories: apiEvent.category ? [apiEvent.category as any] : ['Other'],
    thumbnailUrl: undefined,
    popularity: Math.round(apiEvent.score * 100),
    reasonBlurb: apiEvent.score > 0.8 ? 'Highly recommended' : 'Popular event'
  };
}

export async function fetchEventsFromAPI(
  page: number = 1,
  pageSize: number = 12,
  filters?: {
    dateStart?: string;
    dateEnd?: string;
    category?: string;
    distanceMi?: number;
    lat?: number;
    lon?: number;
  }
): Promise<{ items: EventItem[], total: number }> {
  try {
    const params = new URLSearchParams({
      page: page.toString(),
      page_size: pageSize.toString(),
    });

    if (filters?.dateStart) {
      params.append('date_start', filters.dateStart);
    }
    if (filters?.dateEnd) {
      params.append('date_end', filters.dateEnd);
    }
    if (filters?.category) {
      params.append('category', filters.category);
    }
    if (filters?.distanceMi) {
      params.append('distance_mi', filters.distanceMi.toString());
    }
    if (filters?.lat) {
      params.append('lat', filters.lat.toString());
    }
    if (filters?.lon) {
      params.append('lon', filters.lon.toString());
    }

    const response = await fetch(`${API_BASE_URL}/events?${params.toString()}`);

    if (!response.ok) {
      throw new Error(`API request failed: ${response.status} ${response.statusText}`);
    }

    const apiEvents: ApiEvent[] = await response.json();

    // Convert API events to frontend format
    const items = apiEvents.map(convertApiEventToEventItem);

    // Calculate total pages based on current page and items returned
    // If we got a full page, assume there are more pages
    // If we got less than a full page, we've reached the end
    let total;
    if (items.length === pageSize) {
      // We got a full page, so there are likely more pages
      // Estimate total as current page * pageSize + some buffer
      total = page * pageSize + pageSize;
    } else {
      // We got less than a full page, so this is the last page
      total = (page - 1) * pageSize + items.length;
    }

    return { items, total };
  } catch (error) {
    console.error('Error fetching events from API:', error);
    throw error;
  }
}

export async function checkBackendHealth(): Promise<boolean> {
  try {
    const response = await fetch(`${API_BASE_URL}/healthz`);
    const data = await response.json();
    return data.ok === true;
  } catch (error) {
    console.error('Backend health check failed:', error);
    return false;
  }
}
