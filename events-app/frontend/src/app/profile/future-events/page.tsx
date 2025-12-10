'use client';

import { useState, useEffect } from 'react';
import Link from 'next/link';
import { useProfile } from '@/contexts/profile-context';
import { getUserActivity } from '@/lib/api';
import { EventGrid } from '@/components/event-grid';
import { EventItem } from '@/types/event';
import { ErrorState } from '@/components/error-state';
import { Button } from '@/components/ui/button';
import { Loader2, Calendar, Home } from 'lucide-react';

export default function FutureEventsPage() {
  const { profileId } = useProfile();
  const [events, setEvents] = useState<EventItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!profileId) {
      setError('Please log in to view your future events');
      setIsLoading(false);
      return;
    }

    const loadFutureEvents = async () => {
      try {
        setIsLoading(true);
        setError(null);
        const activity = await getUserActivity(profileId);
        
        // Combine interested and attending events (future events)
        const futureEventsData = [...activity.interested, ...activity.attending];
        
        // Convert to EventItem format
        const futureEvents: EventItem[] = futureEventsData.map((event: any) => ({
          id: String(event.id || event.event_id || ''), // Ensure ID is a string
          title: event.title,
          description: '',
          startAt: event.start_at,
          endAt: event.end_at,
          venue: {
            id: '',
            name: event.venue_name || '',
            address: '',
            city: event.city || '',
            state: event.state || '',
          },
          organizer: {
            id: '',
            name: event.organizer_name || '',
          },
          categories: event.category ? [event.category as any] : [],
          url: event.url,
        }));

        setEvents(futureEvents);
      } catch (err: any) {
        console.error('Failed to load future events:', err);
        setError(err.message || 'Failed to load your future events');
      } finally {
        setIsLoading(false);
      }
    };

    loadFutureEvents();
  }, [profileId]);

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <Loader2 className="h-8 w-8 animate-spin text-[var(--brand)]" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8">
        <ErrorState title="Error Loading Future Events" description={error} />
      </div>
    );
  }

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8">
      <div className="mb-8">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-3">
            <Calendar className="h-6 w-6 text-[var(--brand)]" />
            <h1 className="text-3xl font-bold text-[var(--fg)]">Future Events</h1>
          </div>
          <Button variant="outline" asChild>
            <Link href="/" className="flex items-center gap-2">
              <Home className="h-4 w-4" />
              Back to Home
            </Link>
          </Button>
        </div>
        <p className="text-muted-foreground">
          Events you're interested in or planning to attend
        </p>
      </div>

      {events.length === 0 ? (
        <div className="text-center py-12">
          <Calendar className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
          <h3 className="text-lg font-semibold mb-2">No future events</h3>
          <p className="text-muted-foreground">
            Mark events as interested or attending to see them here
          </p>
        </div>
      ) : (
        <EventGrid items={events} />
      )}
    </div>
  );
}

