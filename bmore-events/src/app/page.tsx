'use client';

import { useState, useEffect, useCallback } from 'react';
import { EventGrid } from '@/components/event-grid';
import { FilterBar } from '@/components/filter-bar';
import { ErrorState } from '@/components/error-state';
import { fetchEventsMock } from '@/lib/data';
import { EventItem, Category } from '@/types/event';

export default function Home() {
  const [events, setEvents] = useState<EventItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(true);

  // Filter state (presentational only - not affecting results yet)
  const [filters, setFilters] = useState<{
    datePreset?: 'Today' | 'This Weekend' | 'Next 7 Days' | 'All';
    categories?: Category[];
    distance?: 5 | 10 | 25 | 50;
  }>({
    datePreset: 'All',
    categories: [],
    distance: 25
  });

  const loadEvents = useCallback(async (pageNum: number, append = false) => {
    try {
      setIsLoading(true);
      setError(null);
      
      const result = await fetchEventsMock(pageNum, 12);
      
      if (append) {
        setEvents(prev => [...prev, ...result.items]);
      } else {
        setEvents(result.items);
      }
      
      setHasMore(result.items.length === 12 && events.length + result.items.length < result.total);
    } catch (err) {
      setError('Failed to load events. Please try again.');
      console.error('Error loading events:', err);
    } finally {
      setIsLoading(false);
    }
  }, [events.length]);

  const handleLoadMore = () => {
    const nextPage = page + 1;
    setPage(nextPage);
    loadEvents(nextPage, true);
  };

  const handleRetry = () => {
    setPage(1);
    loadEvents(1, false);
  };

  const handleFilterChange = (newFilters: typeof filters) => {
    setFilters(newFilters);
    // Note: This is presentational only - Person D will implement actual filtering
  };

  const handleClearFilters = () => {
    setFilters({
      datePreset: 'All',
      categories: [],
      distance: 25
    });
  };

  useEffect(() => {
    loadEvents(1, false);
  }, [loadEvents]);

  if (error) {
    return (
      <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8">
        <ErrorState onRetry={handleRetry} />
      </div>
    );
  }

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8">
      {/* Hero Section */}
      <div className="text-center mb-12">
        <h1 className="font-display font-bold text-4xl md:text-5xl text-[var(--fg)] mb-4">
          Discover Amazing Events
        </h1>
        <p className="text-xl text-muted-foreground max-w-2xl mx-auto">
          Find the best events happening in Baltimore. From music and arts to tech meetups and community volunteering.
        </p>
      </div>

      {/* Filter Bar */}
      <FilterBar
        value={filters}
        onChange={handleFilterChange}
        onClear={handleClearFilters}
      />

      {/* Events Grid */}
      <div aria-live="polite" aria-label="Events list">
        <EventGrid
          items={events}
          isLoading={isLoading && events.length === 0}
          onLoadMore={hasMore ? handleLoadMore : undefined}
          hasMore={hasMore}
        />
      </div>

      {/* Load More Announcement */}
      {isLoading && events.length > 0 && (
        <div className="text-center py-4">
          <p className="text-sm text-muted-foreground">
            Loading more events...
          </p>
        </div>
      )}
    </div>
  );
}
