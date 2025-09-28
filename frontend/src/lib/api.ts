import { EventsResponse, FilterParams } from './types';
import { mockFetchEvents } from './mock';

export async function fetchEvents(params: FilterParams): Promise<EventsResponse> {
  // Always use mocks for now since backend isn't running
  return mockFetchEvents(params);
}
