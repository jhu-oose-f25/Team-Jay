import { EventItem, Category } from '@/types/event';
import eventsData from '@/mocks/events.json';

// Interface for mock data structure
interface MockEvent {
  id: string;
  title: string;
  startAt: string;
  endAt: string;
  venueName: string;
  addressShort?: string;
  city: string;
  distanceMiles?: number;
  categories: string[];
  thumbnailUrl?: string;
  popularity?: number;
  reasonBlurb?: string;
}

// Enhanced ranking algorithm for better event discovery
function calculateEventScore(event: MockEvent): number {
  const now = new Date();
  const eventDate = new Date(event.startAt);
  const timeUntilEvent = eventDate.getTime() - now.getTime();

  // Base popularity score (0-100)
  const popularityScore = event.popularity || 0;

  // Recency boost: events happening soon get higher scores
  const daysUntilEvent = timeUntilEvent / (1000 * 60 * 60 * 24);
  let recencyScore = 0;
  if (daysUntilEvent < 0) {
    recencyScore = -50; // Past events get negative score
  } else if (daysUntilEvent <= 1) {
    recencyScore = 50; // Today/tomorrow events get big boost
  } else if (daysUntilEvent <= 7) {
    recencyScore = 30; // This week events get good boost
  } else if (daysUntilEvent <= 30) {
    recencyScore = 10; // This month events get small boost
  }

  // Engagement boost: events with more attendees get higher scores
  const attendanceRate = 0; // Mock data doesn't have attendance info
  const engagementScore = attendanceRate * 20; // Up to 20 points for high attendance

  // Free events get a small boost for accessibility
  const accessibilityScore = 0; // Mock data doesn't have price info

  // Verified organizers get a trust boost
  const trustScore = 0; // Mock data doesn't have organizer info

  // Category diversity bonus (events with multiple categories)
  const categoryBonus = event.categories.length > 1 ? 2 : 0;

  return popularityScore + recencyScore + engagementScore + accessibilityScore + trustScore + categoryBonus;
}

export async function fetchEventsMock(page = 1, pageSize = 12): Promise<{items: EventItem[], total: number, totalPages: number}> {
  // Simulate API delay
  await new Promise(resolve => setTimeout(resolve, 300));

  // Enhanced sorting algorithm
  const sortedEvents = [...eventsData as MockEvent[]].sort((a, b) => {
    const scoreA = calculateEventScore(a);
    const scoreB = calculateEventScore(b);

    // Primary sort: by calculated score (highest first)
    if (scoreA !== scoreB) {
      return scoreB - scoreA;
    }

    // Secondary sort: by date (soonest first)
    const dateA = new Date(a.startAt).getTime();
    const dateB = new Date(b.startAt).getTime();
    return dateA - dateB;
  });

  // Calculate pagination
  const startIndex = (page - 1) * pageSize;
  const endIndex = startIndex + pageSize;
  const items = sortedEvents.slice(startIndex, endIndex);

  // Convert mock data to EventItem format
  const convertedItems = items.map(item => ({
    id: item.id,
    title: item.title,
    startAt: item.startAt,
    endAt: item.endAt,
    venue: {
      id: `venue-${item.id}`,
      name: item.venueName,
      address: item.venueName,
      city: item.city,
      state: 'MD'
    },
    organizer: {
      id: `org-${item.id}`,
      name: 'Event Organizer'
    },
    distanceMiles: item.distanceMiles,
    categories: item.categories as Category[],
    thumbnailUrl: item.thumbnailUrl,
    popularity: item.popularity,
    reasonBlurb: item.reasonBlurb
  }));

  return {
    items: convertedItems,
    total: sortedEvents.length,
    totalPages: Math.ceil(sortedEvents.length / pageSize)
  };
}
