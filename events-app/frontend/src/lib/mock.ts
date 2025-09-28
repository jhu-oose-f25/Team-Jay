import { EventItem, EventsResponse, FilterParams, CategorySlug } from './types';
import { isToday, isTomorrow, isWeekend, addDays, startOfDay, endOfDay } from 'date-fns';

// Mock events data
const mockEvents: EventItem[] = [
  {
    id: "evt_0001",
    title: "Patterson Park Morning Run",
    startAt: "2025-10-04T12:30:00Z",
    endAt: "2025-10-04T14:00:00Z",
    categorySlugs: ["outdoors"],
    popularity: 0.42,
    venue: { name: "Patterson Park", lat: 39.2899, lng: -76.5800 },
    thumbnailUrl: null,
    organizerName: "Charm City Runners",
    why: "Recent + Outdoors"
  },
  {
    id: "evt_0002",
    title: "Baltimore Jazz Festival",
    startAt: "2025-10-05T18:00:00Z",
    endAt: "2025-10-05T22:00:00Z",
    categorySlugs: ["music", "arts"],
    popularity: 0.78,
    venue: { name: "Inner Harbor", lat: 39.2859, lng: -76.6121 },
    thumbnailUrl: null,
    organizerName: "Baltimore Arts Council",
    why: "Popular + Music"
  },
  {
    id: "evt_0003",
    title: "Tech Meetup: AI & Machine Learning",
    startAt: "2025-10-06T19:00:00Z",
    endAt: "2025-10-06T21:00:00Z",
    categorySlugs: ["tech"],
    popularity: 0.65,
    venue: { name: "Innovation Hub", lat: 39.2904, lng: -76.6122 },
    thumbnailUrl: null,
    organizerName: "Baltimore Tech Community",
    why: "Tech + Recent"
  },
  {
    id: "evt_0004",
    title: "Volunteer Cleanup at Druid Hill Park",
    startAt: "2025-10-07T09:00:00Z",
    endAt: "2025-10-07T12:00:00Z",
    categorySlugs: ["volunteering", "outdoors"],
    popularity: 0.35,
    venue: { name: "Druid Hill Park", lat: 39.3204, lng: -76.6442 },
    thumbnailUrl: null,
    organizerName: "Baltimore Green Space",
    why: "Volunteering + Outdoors"
  },
  {
    id: "evt_0005",
    title: "Art Gallery Opening: Local Artists",
    startAt: "2025-10-08T17:00:00Z",
    endAt: "2025-10-08T20:00:00Z",
    categorySlugs: ["arts", "social"],
    popularity: 0.58,
    venue: { name: "Station North Arts District", lat: 39.3104, lng: -76.6204 },
    thumbnailUrl: null,
    organizerName: "Station North Arts",
    why: "Arts + Social"
  },
  {
    id: "evt_0006",
    title: "Food Truck Festival",
    startAt: "2025-10-09T11:00:00Z",
    endAt: "2025-10-09T18:00:00Z",
    categorySlugs: ["social"],
    popularity: 0.82,
    venue: { name: "Canton Waterfront Park", lat: 39.2804, lng: -76.5704 },
    thumbnailUrl: null,
    organizerName: "Baltimore Food Scene",
    why: "Popular + Social"
  },
  {
    id: "evt_0007",
    title: "Hiking Group: Patapsco Valley",
    startAt: "2025-10-10T08:00:00Z",
    endAt: "2025-10-10T15:00:00Z",
    categorySlugs: ["outdoors", "social"],
    popularity: 0.45,
    venue: { name: "Patapsco Valley State Park", lat: 39.2504, lng: -76.7504 },
    thumbnailUrl: null,
    organizerName: "Maryland Hiking Club",
    why: "Outdoors + Social"
  },
  {
    id: "evt_0008",
    title: "Startup Pitch Night",
    startAt: "2025-10-11T18:30:00Z",
    endAt: "2025-10-11T21:30:00Z",
    categorySlugs: ["tech", "social"],
    popularity: 0.72,
    venue: { name: "Betamore", lat: 39.2804, lng: -76.6104 },
    thumbnailUrl: null,
    organizerName: "Baltimore Startup Community",
    why: "Tech + Popular"
  },
  {
    id: "evt_0009",
    title: "Community Garden Workshop",
    startAt: "2025-10-12T10:00:00Z",
    endAt: "2025-10-12T14:00:00Z",
    categorySlugs: ["volunteering", "outdoors"],
    popularity: 0.28,
    venue: { name: "Clifton Park", lat: 39.3204, lng: -76.6004 },
    thumbnailUrl: null,
    organizerName: "Urban Agriculture Initiative",
    why: "Volunteering + Outdoors"
  },
  {
    id: "evt_0010",
    title: "Live Music at The Crown",
    startAt: "2025-10-13T20:00:00Z",
    endAt: "2025-10-13T23:00:00Z",
    categorySlugs: ["music", "social"],
    popularity: 0.68,
    venue: { name: "The Crown", lat: 39.3104, lng: -76.6104 },
    thumbnailUrl: null,
    organizerName: "Station North Music",
    why: "Music + Social"
  }
];

// Generate more mock events to reach ~100
const generateMoreEvents = (): EventItem[] => {
  const events: EventItem[] = [];
  const categories: CategorySlug[] = ['music', 'arts', 'volunteering', 'tech', 'social', 'outdoors'];
  const venues = [
    { name: "Inner Harbor", lat: 39.2859, lng: -76.6121 },
    { name: "Fells Point", lat: 39.2804, lng: -76.5904 },
    { name: "Canton", lat: 39.2804, lng: -76.5704 },
    { name: "Hampden", lat: 39.3304, lng: -76.6404 },
    { name: "Mount Vernon", lat: 39.3004, lng: -76.6104 },
    { name: "Federal Hill", lat: 39.2704, lng: -76.6104 },
    { name: "Charles Village", lat: 39.3204, lng: -76.6204 },
    { name: "Station North", lat: 39.3104, lng: -76.6204 }
  ];
  
  const organizers = [
    "Baltimore Community Events",
    "Charm City Social",
    "Local Arts Collective",
    "Tech Baltimore",
    "Volunteer Network",
    "Outdoor Adventures",
    "Cultural Exchange",
    "Community Hub"
  ];

  for (let i = 11; i <= 100; i++) {
    const randomCategory = categories[Math.floor(Math.random() * categories.length)];
    const randomVenue = venues[Math.floor(Math.random() * venues.length)];
    const randomOrganizer = organizers[Math.floor(Math.random() * organizers.length)];
    const randomDate = new Date();
    randomDate.setDate(randomDate.getDate() + Math.floor(Math.random() * 30));
    randomDate.setHours(10 + Math.floor(Math.random() * 12), Math.floor(Math.random() * 60), 0, 0);
    
    events.push({
      id: `evt_${i.toString().padStart(4, '0')}`,
      title: `${randomCategory.charAt(0).toUpperCase() + randomCategory.slice(1)} Event ${i}`,
      startAt: randomDate.toISOString(),
      endAt: new Date(randomDate.getTime() + (2 + Math.random() * 4) * 60 * 60 * 1000).toISOString(),
      categorySlugs: [randomCategory],
      popularity: Math.random(),
      venue: randomVenue,
      thumbnailUrl: null,
      organizerName: randomOrganizer,
      why: `${randomCategory.charAt(0).toUpperCase() + randomCategory.slice(1)} + Recent`
    });
  }
  
  return events;
};

const allMockEvents = [...mockEvents, ...generateMoreEvents()];

export function mockFetchEvents(params: FilterParams): Promise<EventsResponse> {
  return new Promise((resolve) => {
    // Simulate network delay
    setTimeout(() => {
      let filteredEvents = [...allMockEvents];
      
      // Filter by date preset
      const now = new Date();
      if (params.datePreset === 'today') {
        filteredEvents = filteredEvents.filter(event => 
          isToday(new Date(event.startAt))
        );
      } else if (params.datePreset === 'weekend') {
        filteredEvents = filteredEvents.filter(event => 
          isWeekend(new Date(event.startAt))
        );
      } else if (params.datePreset === 'next7') {
        const nextWeek = addDays(now, 7);
        filteredEvents = filteredEvents.filter(event => {
          const eventDate = new Date(event.startAt);
          return eventDate >= now && eventDate <= nextWeek;
        });
      }
      
      // Filter by categories (OR match)
      if (params.categories.length > 0) {
        filteredEvents = filteredEvents.filter(event =>
          event.categorySlugs.some(slug => params.categories.includes(slug))
        );
      }
      
      // Filter by distance (if coords provided)
      if (params.coords && params.distance) {
        filteredEvents = filteredEvents.filter(event => {
          if (!event.venue.lat || !event.venue.lng) return true; // Include events without location
          
          const distance = calculateDistance(
            params.coords!.lat,
            params.coords!.lng,
            event.venue.lat,
            event.venue.lng
          );
          
          return distance <= params.distance!;
        });
      }
      
      // Sort by startAt desc
      filteredEvents.sort((a, b) => 
        new Date(b.startAt).getTime() - new Date(a.startAt).getTime()
      );
      
      // Pagination
      const pageSize = 20;
      const startIndex = (params.page - 1) * pageSize;
      const endIndex = startIndex + pageSize;
      const paginatedEvents = filteredEvents.slice(startIndex, endIndex);
      
      resolve({
        items: paginatedEvents,
        page: params.page,
        pageSize,
        hasNextPage: endIndex < filteredEvents.length,
        nextPage: endIndex < filteredEvents.length ? params.page + 1 : undefined
      });
    }, 300); // 300ms delay to simulate network
  });
}

function calculateDistance(lat1: number, lon1: number, lat2: number, lon2: number): number {
  const R = 3958.7613; // Earth's radius in miles
  const dLat = (lat2 - lat1) * Math.PI / 180;
  const dLon = (lon2 - lon1) * Math.PI / 180;
  const a = 
    Math.sin(dLat/2) * Math.sin(dLat/2) +
    Math.cos(lat1 * Math.PI / 180) * Math.cos(lat2 * Math.PI / 180) * 
    Math.sin(dLon/2) * Math.sin(dLon/2);
  const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1-a));
  return R * c;
}
