export type Category = 'Music' | 'Arts' | 'Volunteering' | 'Tech' | 'Social' | 'Outdoors' | 'Other';

export interface EventItem {
  id: string;
  title: string;
  startAt: string; // ISO
  endAt?: string;  // ISO
  venueName: string;
  addressShort?: string; // e.g., "Fells Point"
  city?: string;
  distanceMiles?: number;
  categories: Category[];
  thumbnailUrl?: string;
  popularity?: number; // optional numeric score
  reasonBlurb?: string; // e.g., "New this week · trending"
}
