/**
 * API client for events search with combined filters
 */

const API_BASE_URL = (process.env.NEXT_PUBLIC_API_URL || "/api").replace(
  /\/$/,
  ""
);

export interface SearchParams {
  q?: string;
  lat?: number;
  lon?: number;
  radius?: number;
  start?: string; // ISO timestamp
  end?: string;   // ISO timestamp
  sort?: "relevance" | "distance" | "time";
  limit?: number;
  offset?: number;
}

export interface EventItem {
  id: string;
  title: string;
  description?: string;
  start_time: string;
  end_time?: string;
  venue_name?: string;
  city?: string;
  state?: string;
  lat?: number;
  lon?: number;
  formatted_address?: string;
  category?: string;
  provider?: string;
  score?: number;
  distance_m?: number;
}

export interface SearchResponse {
  items: EventItem[];
  count: number;
  filters: Record<string, any>;
  sort: string;
  latency_ms?: number;
}

/**
 * Search events with combined filters
 */
export async function searchEvents(params: SearchParams): Promise<SearchResponse> {
  // Build query string from params
  const queryParams = new URLSearchParams();
  
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") {
      queryParams.append(key, String(value));
    }
  });

  const url = `${API_BASE_URL}/events/search?${queryParams.toString()}`;
  
  const response = await fetch(url);
  
  if (!response.ok) {
    const error = await response.text();
    throw new Error(`Search failed: ${error}`);
  }
  
  return response.json();
}

/**
 * Get user's geolocation
 */
export function getUserLocation(): Promise<{ lat: number; lon: number }> {
  return new Promise((resolve, reject) => {
    if (!navigator.geolocation) {
      reject(new Error("Geolocation is not supported by your browser"));
      return;
    }

    navigator.geolocation.getCurrentPosition(
      (position) => {
        resolve({
          lat: position.coords.latitude,
          lon: position.coords.longitude,
        });
      },
      (error) => {
        reject(error);
      }
    );
  });
}
