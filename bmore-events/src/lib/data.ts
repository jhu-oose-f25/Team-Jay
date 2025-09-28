import { EventItem } from '@/types/event';
import eventsData from '@/mocks/events.json';

export async function fetchEventsMock(page = 1, pageSize = 12): Promise<{items: EventItem[], total: number}> {
  // Simulate API delay
  await new Promise(resolve => setTimeout(resolve, 300));
  
  // Sort by recency (most recent first) and popularity
  const sortedEvents = [...eventsData].sort((a, b) => {
    const dateA = new Date(a.startAt).getTime();
    const dateB = new Date(b.startAt).getTime();
    const popularityA = a.popularity || 0;
    const popularityB = b.popularity || 0;
    
    // First sort by date (most recent first)
    if (dateA !== dateB) {
      return dateB - dateA;
    }
    
    // Then by popularity (highest first)
    return popularityB - popularityA;
  });
  
  // Calculate pagination
  const startIndex = (page - 1) * pageSize;
  const endIndex = startIndex + pageSize;
  const items = sortedEvents.slice(startIndex, endIndex);
  
  return {
    items: items as EventItem[],
    total: sortedEvents.length
  };
}
