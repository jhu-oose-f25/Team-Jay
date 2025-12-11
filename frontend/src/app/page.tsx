"use client";

import { useState, useEffect, useCallback, useRef } from "react";
import { useRouter } from "next/navigation";
import { EventGrid } from "@/components/event-grid";
import { FilterBar, NoiseLevel, GroupType } from "@/components/filter-bar";
import { ErrorState } from "@/components/error-state";
import { Button } from "@/components/ui/button";
import { fetchEventsFromAPI, getProfileFeedback } from "@/lib/api";
import { fetchEventsMock } from "@/lib/data";
import { EventItem, Category } from "@/types/event";
import { useSearch } from "@/contexts/search-context";
import { useProfile } from "@/contexts/profile-context";
import { InterestsPicker } from "@/components/interests-picker";

type FilterState = {
  datePreset?: "Today" | "This Weekend" | "Next 7 Days" | "All";
  categories?: Category[];
  noiseLevels?: NoiseLevel[];
  groupTypes?: GroupType[];
  distance?: 5 | 10 | 25 | 50 | undefined;
  rankBy?:
    | "score"
    | "date_asc"
    | "date_desc"
    | "distance"
    | "title_asc"
    | "title_desc";
  bookmarkedOnly?: boolean;
  friendsOnly?: boolean;
};

const createDefaultFilters = (): FilterState => ({
  datePreset: "All",
  categories: [],
  noiseLevels: [],
  groupTypes: [],
  distance: undefined,
  rankBy: "score",
  bookmarkedOnly: false,
  friendsOnly: false,
});

export default function Home() {
  const router = useRouter();
  const [events, setEvents] = useState<EventItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [currentPage, setCurrentPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [backendConnected, setBackendConnected] = useState<boolean | null>(
    null
  );
  const [showInterestsPicker, setShowInterestsPicker] = useState(false);
  const [hasCheckedInitialInterests, setHasCheckedInitialInterests] = useState(false);
  const [feedbackMap, setFeedbackMap] = useState<Record<string, number>>({});
  const { search } = useSearch();
  const { profileId, userInterests, isLoading: profileLoading } = useProfile();

  // Redirect to login if not logged in (but wait for profile to load first)
  useEffect(() => {
    // Only redirect if profile has finished loading and there's no profileId
    // Add a small delay to avoid race condition after login/signup
    if (!profileLoading && !profileId && typeof window !== 'undefined') {
      // Check if we're already on login/signup page to avoid redirect loop
      const currentPath = window.location.pathname;
      if (!currentPath.startsWith('/login') && !currentPath.startsWith('/signup')) {
        // Small delay to allow profile to initialize after login
        const timer = setTimeout(() => {
          // Double-check profileId hasn't been set in the meantime
          const storedProfileId = localStorage.getItem('profile_id');
          if (!storedProfileId) {
            router.push('/login');
          }
        }, 500);
        return () => clearTimeout(timer);
      }
    }
  }, [profileId, profileLoading, router]);

  // Filter state
  const [filters, setFilters] = useState<FilterState>(() => createDefaultFilters());

  // Helper function to convert date presets to date ranges
  const getDateFilters = useCallback(() => {
    const now = new Date();
    const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());

    switch (filters.datePreset) {
      case "Today":
        return {
          start: today.toISOString(),
          end: new Date(today.getTime() + 24 * 60 * 60 * 1000).toISOString(),
        };
      case "This Weekend":
        const saturday = new Date(today);
        saturday.setDate(today.getDate() + (6 - today.getDay()));
        const sunday = new Date(saturday);
        sunday.setDate(saturday.getDate() + 1);
        return {
          start: saturday.toISOString(),
          end: new Date(sunday.getTime() + 24 * 60 * 60 * 1000).toISOString(),
        };
      case "Next 7 Days":
        return {
          start: today.toISOString(),
          end: new Date(
            today.getTime() + 7 * 24 * 60 * 60 * 1000
          ).toISOString(),
        };
      default:
        return {
          start: today.toISOString(),
          end: new Date(
            today.getTime() + 180 * 24 * 60 * 60 * 1000
          ).toISOString(),
        };
    }
  }, [filters.datePreset]);

  // Debounced search - wait for user to stop typing before making API call
  const [debouncedSearch, setDebouncedSearch] = useState(search);
  const searchTimeoutRef = useRef<NodeJS.Timeout | null>(null);

  // Debounce the search input (wait 500ms after user stops typing)
  useEffect(() => {
    if (searchTimeoutRef.current) {
      clearTimeout(searchTimeoutRef.current);
    }
    searchTimeoutRef.current = setTimeout(() => {
      setDebouncedSearch(search);
    }, 500); // 500ms delay

    return () => {
      if (searchTimeoutRef.current) {
        clearTimeout(searchTimeoutRef.current);
      }
    };
  }, [search]);

  const loadEvents = useCallback(
    async (pageNum: number) => {
      try {
        setIsLoading(true);
        setError(null);

        // Try backend API first, fallback to mock data
        try {
          console.log("Trying backend API for events");
          const dateFilters = getDateFilters();
          const result = await fetchEventsFromAPI(pageNum, 12, {
            dateStart: dateFilters.start,
            dateEnd: dateFilters.end,
            categories: filters.categories, // Pass all selected categories
            noiseLevels: filters.noiseLevels, // Pass noise level preferences
            groupTypes: filters.groupTypes, // Pass group type preferences
            distanceMi: filters.distance,
            lat: 39.3302, // JHU coordinates
            lon: -76.6219,
            rankBy: filters.rankBy,
            profileId: profileId || undefined,
            strategy: profileId ? "bandit" : "classic", // Use classic for better provider diversity
            explain: true,
            bookmarkedOnly: filters.bookmarkedOnly,
            search: debouncedSearch || undefined, // Pass debounced search query to backend
          });

          // Set backend as connected
          setBackendConnected(true);

          // Use the total pages from the API response
          const calculatedTotalPages =
            result.totalPages || Math.ceil(result.total / 12);
          console.log(
            `Backend total events: ${result.total}, Total pages: ${calculatedTotalPages}`
          );
          setTotalPages(calculatedTotalPages);
          console.log(`Set totalPages to: ${calculatedTotalPages}`);

          setEvents(result.items);
          setCurrentPage(pageNum);
        } catch (apiError) {
          console.error("Backend API failed:", apiError);
          setBackendConnected(false);
          
          // Extract more detailed error information
          let errorMessage = "Failed to load events. Please try again.";
          if (apiError instanceof Error) {
            errorMessage = apiError.message;
            // Log the full error for debugging
            console.error("Full API error details:", {
              message: apiError.message,
              name: apiError.name,
              stack: apiError.stack,
              filters: filters,
            });
          } else {
            console.error("Unknown API error:", apiError);
          }
          
          // Don't use mock data - show error instead
          throw new Error(errorMessage);
        }
      } catch (err) {
        // Provide more detailed error message
        const errorMsg = err instanceof Error 
          ? err.message 
          : "Failed to load events. Please try again.";
        setError(errorMsg);
        console.error("Error loading events:", {
          error: err,
          filters: filters,
          profileId: profileId,
        });
      } finally {
        setIsLoading(false);
      }
    },
    [filters, profileId, getDateFilters, userInterests, debouncedSearch]
  );

  const handlePageChange = (newPage: number) => {
    if (newPage >= 1 && newPage <= totalPages && newPage !== currentPage) {
      loadEvents(newPage);
    }
  };

  const handleRetry = () => {
    setCurrentPage(1);
    loadEvents(1);
  };

  // Reload events when debounced search changes
  useEffect(() => {
    if (profileId && !profileLoading) {
      setCurrentPage(1);
      loadEvents(1);
    }
  }, [debouncedSearch]); // eslint-disable-line react-hooks/exhaustive-deps

  // Load feedback for the current user
  useEffect(() => {
    if (profileId && !profileLoading) {
      const loadFeedback = async () => {
        try {
          const feedbackResponse = await getProfileFeedback(profileId);
          const map: Record<string, number> = {};
          // Use 'items' as that's what the API returns
          const feedbackItems = feedbackResponse?.items || [];
          feedbackItems.forEach((item) => {
            map[item.event_id] = item.rating;
          });
          setFeedbackMap(map);
        } catch (err) {
          console.error("Failed to load feedback:", err);
        }
      };
      loadFeedback();
    }
  }, [profileId, profileLoading]);

  // Filter events based on current filters
  // Note: If backend is connected, most filtering (including search) is done server-side
  // This frontend filtering is only for additional client-side filtering when backend is not connected
  const filteredEvents = events.filter((event) => {
    // Search filter is now handled by backend, so skip client-side search filtering
    // when backend is connected
    if (search && !backendConnected) {
      const searchTerm = search.toLowerCase();
      const matchesSearch =
        event.title.toLowerCase().includes(searchTerm) ||
        (event.venue?.name || "").toLowerCase().includes(searchTerm) ||
        event.categories.some((cat) =>
          cat.toLowerCase().includes(searchTerm)
        ) ||
        ((event.venue?.addressShort || event.venue?.city) &&
          (event.venue?.addressShort || event.venue?.city)
            ?.toLowerCase()
            .includes(searchTerm)) ||
        (event.organizer?.name &&
          event.organizer.name.toLowerCase().includes(searchTerm));

      if (!matchesSearch) return false;
    }

    // Additional client-side filtering only if backend is not connected
    if (!backendConnected) {
      // Category filter
      if (filters.categories && filters.categories.length > 0) {
        const hasMatchingCategory = event.categories.some((cat) =>
          filters.categories!.includes(cat)
        );
        if (!hasMatchingCategory) return false;
      }

      // Distance filter
      if (filters.distance && event.distanceMiles) {
        if (event.distanceMiles > filters.distance) return false;
      }

      // Date filter (simplified - would need more complex date logic for production)
      if (filters.datePreset && filters.datePreset !== "All") {
        const eventDate = new Date(event.startAt);
        const now = new Date();
        const today = new Date(
          now.getFullYear(),
          now.getMonth(),
          now.getDate()
        );

        switch (filters.datePreset) {
          case "Today":
            const isToday = eventDate.toDateString() === today.toDateString();
            if (!isToday) return false;
            break;
          case "This Weekend":
            const dayOfWeek = eventDate.getDay();
            const isWeekend = dayOfWeek === 0 || dayOfWeek === 6; // Sunday or Saturday
            if (!isWeekend) return false;
            break;
          case "Next 7 Days":
            const weekFromNow = new Date(
              today.getTime() + 7 * 24 * 60 * 60 * 1000
            );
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
    setFilters(createDefaultFilters());
  };

  useEffect(() => {
    if (!profileLoading) {
      loadEvents(1);
    }
  }, [loadEvents, profileLoading]);

  // Reload events when filters change
  useEffect(() => {
    if (!profileLoading) {
      // Clear events immediately to prevent showing stale data
      setEvents([]);
      loadEvents(1);
    }
  }, [
    filters.datePreset,
    filters.categories,
    filters.noiseLevels,
    filters.groupTypes,
    filters.distance,
    filters.rankBy,
    filters.bookmarkedOnly,
    filters.friendsOnly,
    profileLoading,
    loadEvents,
  ]);

  // Reload events when interests change
  useEffect(() => {
    if (!profileLoading && profileId && userInterests.length > 0) {
      loadEvents(1);
    }
  }, [userInterests, profileLoading, profileId, loadEvents]);

  // Show interests picker if user has no interests set (only once on initial load)
  useEffect(() => {
    if (!profileLoading && profileId && !hasCheckedInitialInterests) {
      setHasCheckedInitialInterests(true);
      
      // Check if user has dismissed the modal before
      const hasSeenInterestsPicker = localStorage.getItem(`interests_picker_seen_${profileId}`);
      
      // Only show if they have no interests AND haven't seen the picker before
      if (userInterests.length === 0 && !hasSeenInterestsPicker) {
        setShowInterestsPicker(true);
      }
    }
  }, [profileLoading, profileId, userInterests.length, hasCheckedInitialInterests]);

  if (error) {
    return (
      <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8">
        <ErrorState 
          onRetry={handleRetry}
          description={error} // Show the actual error message
        />
      </div>
    );
  }

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8">
      {/* Interests Picker Modal */}
      {showInterestsPicker && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-lg max-w-4xl w-full max-h-[90vh] overflow-y-auto">
            <div className="p-6">
              <div className="flex justify-between items-center mb-4">
                <h2 className="text-2xl font-bold">Set Your Interests</h2>
                <Button
                  variant="ghost"
                  onClick={() => {
                    setShowInterestsPicker(false);
                    if (profileId) {
                      localStorage.setItem(`interests_picker_seen_${profileId}`, 'true');
                    }
                  }}
                  className="text-gray-500 hover:text-gray-700"
                >
                  ✕
                </Button>
              </div>
              <InterestsPicker 
                onSaveSuccess={() => {
                  // Optionally close modal after successful save
                  // User can still click "Continue to Events" if they want to review
                }}
              />
              <div className="flex justify-end mt-6">
                <Button
                  onClick={() => {
                    setShowInterestsPicker(false);
                    if (profileId) {
                      localStorage.setItem(`interests_picker_seen_${profileId}`, 'true');
                    }
                  }}
                  className="px-6"
                >
                  Continue to Events
                </Button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Header Section */}
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between mb-8 gap-4">
        {/* Title Section */}
        <div className="flex-1">
          <h1 className="font-display font-bold text-3xl md:text-4xl text-[var(--fg)] mb-2">
            {profileId && userInterests.length > 0
              ? "Your Personalized Events"
              : "Discover Amazing Events"}
          </h1>
          <p className="text-lg text-muted-foreground">
            {profileId && userInterests.length > 0
              ? "Events tailored to your interests"
              : "Find the best events happening in Baltimore"}
          </p>
        </div>

        {/* Active Filters and Status */}
        <div className="flex flex-col lg:items-end gap-3">
          {/* Interests Management */}
          {profileId && (
            <div className="flex gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setShowInterestsPicker(true)}
              >
                {userInterests.length > 0
                  ? "Update Interests"
                  : "Set Interests"}
              </Button>
            </div>
          )}

          {/* Active Filter Tags */}
          <div className="flex flex-wrap gap-2 justify-center lg:justify-end">
            {filters.datePreset && filters.datePreset !== "All" && (
              <span className="inline-flex items-center px-2 py-1 rounded-full text-xs bg-[#f59e0b]/10 text-[#d97706] border border-[#f59e0b]/20">
                {filters.datePreset}
              </span>
            )}
            {filters.categories?.map((category) => (
              <span
                key={category}
                className="inline-flex items-center px-2 py-1 rounded-full text-xs bg-[var(--brand)]/10 text-[var(--brand-700)] border border-[var(--brand)]/20"
              >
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
              <div
                className={`w-2 h-2 rounded-full ${
                  backendConnected ? "bg-green-500" : "bg-yellow-500"
                }`}
              ></div>
              <span className="text-muted-foreground">
                {backendConnected ? "Live data" : "Sample data"}
              </span>
              {profileId && userInterests.length > 0 && (
                <>
                  <span className="text-muted-foreground">•</span>
                  <span className="text-blue-600 font-medium">
                    Personalized ({userInterests.length} interests)
                  </span>
                </>
              )}
              <span className="text-muted-foreground">•</span>
              <span className="text-muted-foreground">
                {currentPage} of {totalPages} ({totalPages} total pages)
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
          feedbackMap={feedbackMap}
          onFeedbackSubmitted={async () => {
            // Reload events and refresh feedback
            loadEvents(currentPage);
            if (profileId) {
              try {
                const feedbackResponse = await getProfileFeedback(profileId);
                const map: Record<string, number> = {};
                const feedbackItems = feedbackResponse?.items || [];
                feedbackItems.forEach((item) => {
                  map[item.event_id] = item.rating;
                });
                setFeedbackMap(map);
              } catch (err) {
                console.error("Failed to refresh feedback:", err);
              }
            }
          }}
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
              Page {currentPage} of {totalPages} ({totalPages} total pages)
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
