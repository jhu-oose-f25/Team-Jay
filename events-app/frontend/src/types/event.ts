export type Category =
  | "Music"
  | "Arts & Theatre"
  | "Social"
  | "Sports"
  | "Academic"
  | "Film"
  | "Tech"
  | "Volunteering"
  | "Outdoors"
  | "Food"
  | "Other";

export interface Venue {
  id: string;
  name: string;
  address: string;
  addressShort?: string; // e.g., "Fells Point"
  city: string;
  state: string;
  zipCode?: string;
  latitude?: number;
  longitude?: number;
  capacity?: number;
  website?: string;
  phone?: string;
}

export interface Organizer {
  id: string;
  name: string;
  email?: string;
  website?: string;
  description?: string;
  verified?: boolean;
}

export type FriendActivityStatus =
  | "bookmarked"
  | "interested"
  | "attending"
  | "attended";

export interface FriendActivity {
  profileId: string;
  displayName?: string;
  username?: string;
  status: FriendActivityStatus;
}

export interface EventItem {
  id: string;
  title: string;
  description?: string;
  startAt: string; // ISO
  endAt?: string; // ISO
  venue: Venue;
  organizer: Organizer;
  provider?: string; // Source/provider (e.g., 'ticketmaster', 'eventbrite', 'jhu_events')
  city?: string;
  state?: string;
  distanceMiles?: number;
  categories: Category[];
  thumbnailUrl?: string;
  popularity?: number; // optional numeric score
  reasonBlurb?: string; // e.g., "New this week · trending"
  explanations?: string[]; // AI-generated explanations for recommendations
  price?: {
    amount: number;
    currency: string;
    isFree: boolean;
  };
  maxAttendees?: number;
  currentAttendees?: number;
  tags?: string[];
  city?: string;
  state?: string;
  provider?: string;
  friendsGoingCount?: number;
  friendsInterestedCount?: number;
  friendsAttendedCount?: number;
  friendsSavedCount?: number;
  friendActivities?: FriendActivity[];
  friendRecommendationReason?: string;
}
