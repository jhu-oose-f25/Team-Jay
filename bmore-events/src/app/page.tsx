'use client';

import { useState, useEffect, useCallback } from 'react';
import { EventGrid } from '@/components/event-grid';
import { FilterBar } from '@/components/filter-bar';
import { ErrorState } from '@/components/error-state';
import { fetchEventsMock } from '@/lib/data';
import { EventItem, Category } from '@/types/event';
import { useSearch } from '@/contexts/search-context';

export default function Home() {
  const [events, setEvents] = useState<EventItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(true);
  const { search } = useSearch();

  // Filter state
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

  // Filter events based on current filters
  const filteredEvents = events.filter((event) => {
    // Search filter
    if (search) {
      const searchTerm = search.toLowerCase();
      const matchesSearch =
        event.title.toLowerCase().includes(searchTerm) ||
        event.venueName.toLowerCase().includes(searchTerm) ||
        event.categories.some(cat => cat.toLowerCase().includes(searchTerm)) ||
        (event.addressShort && event.addressShort.toLowerCase().includes(searchTerm));

      if (!matchesSearch) return false;
    }

    // Category filter
    if (filters.categories && filters.categories.length > 0) {
      const hasMatchingCategory = event.categories.some(cat =>
        filters.categories!.includes(cat)
      );
      if (!hasMatchingCategory) return false;
    }

    // Distance filter
    if (filters.distance && event.distanceMiles) {
      if (event.distanceMiles > filters.distance) return false;
    }

    // Date filter (simplified - would need more complex date logic for production)
    if (filters.datePreset && filters.datePreset !== 'All') {
      const eventDate = new Date(event.startAt);
      const now = new Date();
      const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());

      switch (filters.datePreset) {
        case 'Today':
          const isToday = eventDate.toDateString() === today.toDateString();
          if (!isToday) return false;
          break;
        case 'This Weekend':
          const dayOfWeek = eventDate.getDay();
          const isWeekend = dayOfWeek === 0 || dayOfWeek === 6; // Sunday or Saturday
          if (!isWeekend) return false;
          break;
        case 'Next 7 Days':
          const weekFromNow = new Date(today.getTime() + 7 * 24 * 60 * 60 * 1000);
          if (eventDate < today || eventDate > weekFromNow) return false;
          break;
      }
    }

    return true;
  });

  const handleFilterChange = (newFilters: typeof filters) => {
    setFilters(newFilters);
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
          items={filteredEvents}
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
