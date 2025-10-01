'use client';

import { useState, useEffect, useCallback } from 'react';
import { EventGrid } from '@/components/event-grid';
import { FilterBar } from '@/components/filter-bar';
import { ErrorState } from '@/components/error-state';
import { Button } from '@/components/ui/button';
import { fetchEventsFromAPI } from '@/lib/api';
import { fetchEventsMock } from '@/lib/data';
import { EventItem, Category } from '@/types/event';
import { useSearch } from '@/contexts/search-context';

export default function Home() {
  const [events, setEvents] = useState<EventItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [currentPage, setCurrentPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [backendConnected, setBackendConnected] = useState<boolean | null>(null);
  const { search } = useSearch();

  // Filter state
  const [filters, setFilters] = useState<{
    datePreset?: 'Today' | 'This Weekend' | 'Next 7 Days' | 'All';
    categories?: Category[];
    distance?: 5 | 10 | 25 | 50 | undefined;
  }>({
    datePreset: 'All',
    categories: [],
    distance: undefined
  });

  const loadEvents = useCallback(async (pageNum: number) => {
    try {
      setIsLoading(true);
      setError(null);

      // Try backend API first, fallback to mock data
      try {
        console.log('Trying backend API for events');
        const dateFilters = getDateFilters();
        
        // Handle multiple categories by fetching all and filtering client-side if needed
        let allEvents: EventItem[] = [];
        
        if (filters.categories && filters.categories.length > 0) {
          // Fetch events for each category and combine them
          const categoryResults = await Promise.all(
            filters.categories.map(category =>
              fetchEventsFromAPI(pageNum, 50, { // Fetch more to account for overlap
                dateStart: dateFilters.start,
                dateEnd: dateFilters.end,
                category: category,
                distanceMi: filters.distance,
                lat: 39.3302, // JHU coordinates
                lon: -76.6219
              })
            )
          );
          
          // Combine and deduplicate events by ID
          const eventMap = new Map<string, EventItem>();
          categoryResults.forEach(result => {
            result.items.forEach(event => {
              eventMap.set(event.id, event);
            });
          });
          
          allEvents = Array.from(eventMap.values());
          
          // Sort by popularity (same as backend would do)
          allEvents.sort((a, b) => (b.popularity || 0) - (a.popularity || 0));
          
          // Paginate the combined results
          const startIndex = (pageNum - 1) * 12;
          const paginatedEvents = allEvents.slice(startIndex, startIndex + 12);
          
          setEvents(paginatedEvents);
          setTotalPages(Math.ceil(allEvents.length / 12));
        } else {
          // No category filter, fetch normally
          const result = await fetchEventsFromAPI(pageNum, 12, {
            dateStart: dateFilters.start,
            dateEnd: dateFilters.end,
            distanceMi: filters.distance,
            lat: 39.3302, // JHU coordinates
            lon: -76.6219
          });
          
          setEvents(result.items);
          const totalEvents = result.total || 1000;
          const calculatedTotalPages = Math.ceil(totalEvents / 12);
          setTotalPages(calculatedTotalPages);
        }

        // Set backend as connected
        setBackendConnected(true);
        setCurrentPage(pageNum);
      } catch (apiError) {
        console.log('Backend API failed, using mock data:', apiError);
        setBackendConnected(false);

        // Use mock data as fallback
        const result = await fetchEventsMock(pageNum, 12);
        setTotalPages(Math.ceil(result.total / 12));
        setEvents(result.items);
        setCurrentPage(pageNum);
      }
    } catch (err) {
      setError('Failed to load events. Please try again.');
      console.error('Error loading events:', err);
    } finally {
      setIsLoading(false);
    }
  }, [filters]);

  // Helper function to convert date presets to date ranges
  const getDateFilters = () => {
    const now = new Date();
    const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());

    switch (filters.datePreset) {
      case 'Today':
        return {
          start: today.toISOString(),
          end: new Date(today.getTime() + 24 * 60 * 60 * 1000).toISOString()
        };
      case 'This Weekend':
        const saturday = new Date(today);
        saturday.setDate(today.getDate() + (6 - today.getDay()));
        const sunday = new Date(saturday);
        sunday.setDate(saturday.getDate() + 1);
        return {
          start: saturday.toISOString(),
          end: new Date(sunday.getTime() + 24 * 60 * 60 * 1000).toISOString()
        };
      case 'Next 7 Days':
        return {
          start: today.toISOString(),
          end: new Date(today.getTime() + 7 * 24 * 60 * 60 * 1000).toISOString()
        };
      default:
        return {
          start: today.toISOString(),
          end: new Date(today.getTime() + 180 * 24 * 60 * 60 * 1000).toISOString()
        };
    }
  };

  const handlePageChange = (newPage: number) => {
    if (newPage >= 1 && newPage <= totalPages && newPage !== currentPage) {
      loadEvents(newPage);
    }
  };

  const handleRetry = () => {
    setCurrentPage(1);
    loadEvents(1);
  };

  // Filter events based on current filters
  // Note: If backend is connected, most filtering is done server-side
  // This frontend filtering is mainly for search and additional client-side filtering
  const filteredEvents = events.filter((event) => {
    // Search filter (only if search is active)
    if (search) {
      const searchTerm = search.toLowerCase();
      const matchesSearch =
        event.title.toLowerCase().includes(searchTerm) ||
        (event.venue?.name || (event as any).venueName || '').toLowerCase().includes(searchTerm) ||
        event.categories.some(cat => cat.toLowerCase().includes(searchTerm)) ||
        ((event.venue?.addressShort || event.venue?.city || (event as any).addressShort || (event as any).city) &&
         (event.venue?.addressShort || event.venue?.city || (event as any).addressShort || (event as any).city).toLowerCase().includes(searchTerm)) ||
        (event.organizer?.name && event.organizer.name.toLowerCase().includes(searchTerm));

      if (!matchesSearch) return false;
    }

    // Additional client-side filtering only if backend is not connected
    if (!backendConnected) {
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
      distance: undefined
    });
  };

  useEffect(() => {
    loadEvents(1);
  }, [loadEvents]);

  // Reload events when filters change
  useEffect(() => {
    if (events.length > 0) {
      loadEvents(1);
    }
  }, [filters.datePreset, filters.categories, filters.distance]);

  if (error) {
    return (
      <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8">
        <ErrorState onRetry={handleRetry} />
      </div>
    );
  }

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8">
      {/* Header Section */}
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between mb-8 gap-4">
        {/* Title Section */}
        <div className="flex-1">
          <h1 className="font-display font-bold text-3xl md:text-4xl text-[var(--fg)] mb-2">
            Discover Amazing Events
          </h1>
          <p className="text-lg text-muted-foreground">
            Find the best events happening in Baltimore
          </p>
        </div>

        {/* Active Filters and Status */}
        <div className="flex flex-col lg:items-end gap-3">
          {/* Active Filter Tags */}
          <div className="flex flex-wrap gap-2 justify-center lg:justify-end">
            {filters.datePreset && filters.datePreset !== 'All' && (
              <span className="inline-flex items-center px-2 py-1 rounded-full text-xs bg-[#f59e0b]/10 text-[#d97706] border border-[#f59e0b]/20">
                {filters.datePreset}
              </span>
            )}
            {filters.categories?.map((category) => (
              <span key={category} className="inline-flex items-center px-2 py-1 rounded-full text-xs bg-[var(--brand)]/10 text-[var(--brand-700)] border border-[var(--brand)]/20">
                {category}
              </span>
            ))}
            {filters.distance && (
              <span className="inline-flex items-center px-2 py-1 rounded-full text-xs bg-[var(--accent)]/20 text-[#b8860b] border border-[var(--accent)]/30">
                &lt;{filters.distance} mi
              </span>
            )}
          </div>

          {/* Status Indicator */}
          {backendConnected !== null && (
            <div className="flex items-center gap-2 text-sm">
              <div className={`w-2 h-2 rounded-full ${backendConnected ? 'bg-green-500' : 'bg-yellow-500'}`}></div>
              <span className="text-muted-foreground">
                {backendConnected ? 'Live data' : 'Sample data'}
              </span>
              <span className="text-muted-foreground">•</span>
              <span className="text-muted-foreground">
                {currentPage} of {totalPages}
              </span>
            </div>
          )}
        </div>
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
        />
      </div>

      {/* Pagination Controls */}
      {totalPages > 1 && (
        <div className="flex justify-center items-center gap-4 py-8">
          <Button
            onClick={() => handlePageChange(currentPage - 1)}
            disabled={currentPage === 1 || isLoading}
            variant="outline"
            className="px-4 py-2"
          >
            Previous
          </Button>

          <div className="flex items-center gap-2">
            <span className="text-sm text-muted-foreground">
              Page {currentPage} of {totalPages}
            </span>
          </div>

          <Button
            onClick={() => handlePageChange(currentPage + 1)}
            disabled={currentPage === totalPages || isLoading}
            variant="outline"
            className="px-4 py-2"
          >
            Next
          </Button>
        </div>
      )}

    </div>
  );
}
