'use client';

import { Button } from '@/components/ui/button';
import { EventCard, EventCardSkeleton } from './event-card';
import { EventItem } from '@/types/event';

interface EventGridProps {
  items: EventItem[];
  isLoading?: boolean;
  onLoadMore?: () => void;
  hasMore?: boolean;
}

export function EventGrid({ items, isLoading = false, onLoadMore, hasMore = false }: EventGridProps) {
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
    <div className="space-y-8">
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
        {items.map((event) => (
          <EventCard key={event.id} event={event} />
        ))}
      </div>

      {hasMore && (
        <div className="flex justify-center">
          <Button
            onClick={onLoadMore}
            disabled={isLoading}
            className="bg-[var(--brand)] hover:bg-[var(--brand-600)] text-white focus-ring"
          >
            {isLoading ? 'Loading...' : 'Load more'}
          </Button>
        </div>
      )}
    </div>
  );
}
