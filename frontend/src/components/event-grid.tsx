'use client';

import { EventCard, EventCardSkeleton } from './event-card';
import { EventItem } from '@/types/event';

interface EventGridProps {
  items: EventItem[];
  isLoading?: boolean;
  onFeedbackSubmitted?: () => void;
  onBookmarkChange?: (eventId: string, isBookmarked: boolean) => void;
  initialBookmarkStatus?: boolean;
  feedbackMap?: Record<string, number>; // Map of eventId -> rating
}

export function EventGrid({ items, isLoading = false, onFeedbackSubmitted, onBookmarkChange, initialBookmarkStatus, feedbackMap }: EventGridProps) {
  if (isLoading && items.length === 0) {
    return (
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
        {Array.from({ length: 9 }).map((_, index) => (
          <EventCardSkeleton key={index} />
        ))}
      </div>
    );
  }

  if (items.length === 0) {
    return (
      <div className="text-center py-16">
        <div className="text-6xl mb-4">🧭</div>
        <h3 className="text-xl font-display font-bold text-[var(--fg)] mb-2">
          No events yet
        </h3>
        <p className="text-muted-foreground">
          Try adjusting filters or check back soon.
        </p>
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
      {items.map((event) => (
        <EventCard 
          key={event.id} 
          event={event} 
          onFeedbackSubmitted={onFeedbackSubmitted}
          onBookmarkChange={onBookmarkChange}
          initialBookmarkStatus={initialBookmarkStatus}
          existingFeedbackRating={feedbackMap?.[event.id]}
        />
      ))}
    </div>
  );
}
