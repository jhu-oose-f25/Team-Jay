import { EventItem, Category, FriendActivity } from "@/types/event";

export const API_BASE_URL = (process.env.NEXT_PUBLIC_API_BASE_URL || process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000").replace(
  /\/$/,
  ""
);

export interface ApiEvent {
  id: string;
  title: string;
  start_at: string;
  end_at: string;
  url?: string;
  category?: string;
  venue_name?: string;
  city?: string;
  state?: string;
  organizer_name?: string;
  provider?: string;
  distance_mi?: number;
  score: number;
  explanations?: string[];
  lat?: number;
  lon?: number;
  street?: string;
  postal_code?: string;
  friends_attending?: number;
  friends_interested?: number;
  friends_attended?: number;
  friends_bookmarked?: number;
  friend_activity?: ApiFriendActivity[];
  friend_recommendation_reason?: string;
}

export interface ApiFriendActivity {
  profile_id: string;
  display_name?: string;
  username?: string;
  status: FriendActivity["status"];
}

export interface ApiEventsResponse {
  items: ApiEvent[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

// Convert API event to frontend EventItem format
function convertApiEventToEventItem(apiEvent: ApiEvent): EventItem {
  const friendActivities: FriendActivity[] =
    apiEvent.friend_activity?.map((activity) => ({
      profileId: activity.profile_id,
      displayName: activity.display_name,
      username: activity.username,
      status: activity.status,
    })) || [];
  const friendReason = apiEvent.friend_recommendation_reason || undefined;

  return {
    id: apiEvent.id,
    title: apiEvent.title,
    startAt: apiEvent.start_at,
    endAt: apiEvent.end_at,
    venue: {
      id: `venue-${apiEvent.id}`,
      name: apiEvent.venue_name || "Unknown Venue",
      address: apiEvent.venue_name || "Unknown Venue",
      addressShort: apiEvent.city,
      city: apiEvent.city || "Baltimore",
      state: apiEvent.state || "MD",
      zipCode: apiEvent.postal_code,
      latitude: apiEvent.lat,
      longitude: apiEvent.lon,
    },
    organizer: {
      id: `org-${apiEvent.id}`,
      name: apiEvent.organizer_name || apiEvent.provider || "Event Organizer",
    },
    provider: apiEvent.provider,
    city: apiEvent.city || undefined,
    state: apiEvent.state || undefined,
    distanceMiles: apiEvent.distance_mi,
    categories:
      apiEvent.category && apiEvent.category !== "Uncategorized"
        ? [apiEvent.category as Category]
        : ["Other"],
    thumbnailUrl: undefined,
    popularity: Math.round(apiEvent.score * 100),
    reasonBlurb:
      friendReason ||
      (apiEvent.score > 0.8 ? "Highly recommended" : "Popular event"),
    explanations: apiEvent.explanations,
    friendsGoingCount: apiEvent.friends_attending,
    friendsInterestedCount: apiEvent.friends_interested,
    friendsAttendedCount: apiEvent.friends_attended,
    friendsSavedCount: apiEvent.friends_bookmarked,
    friendActivities: friendActivities.length ? friendActivities : undefined,
    friendRecommendationReason: friendReason,
  };
}

export async function fetchEventsFromAPI(
  page: number = 1,
  pageSize: number = 12,
  filters?: {
    dateStart?: string;
    dateEnd?: string;
    categories?: string[];
    noiseLevels?: string[];
    groupTypes?: string[];
    distanceMi?: number;
    lat?: number;
    lon?: number;
    rankBy?: string;
    profileId?: string;
    strategy?: "bandit" | "classic";
    explain?: boolean;
    bookmarkedOnly?: boolean;
    search?: string;
  }
): Promise<{ items: EventItem[]; total: number; totalPages?: number }> {
  try {
    const params = new URLSearchParams({
      page: page.toString(),
      page_size: pageSize.toString(),
    });

    if (filters?.dateStart) {
      params.append("date_start", filters.dateStart);
    }
    if (filters?.dateEnd) {
      params.append("date_end", filters.dateEnd);
    }
    if (filters?.categories && filters.categories.length > 0) {
      params.append("categories", filters.categories.join(","));
    }
    if (filters?.noiseLevels && filters.noiseLevels.length > 0) {
      params.append("noise_levels", filters.noiseLevels.join(","));
    }
    if (filters?.groupTypes && filters.groupTypes.length > 0) {
      params.append("group_types", filters.groupTypes.join(","));
    }
    if (filters?.distanceMi) {
      params.append("distance_mi", filters.distanceMi.toString());
    }
    if (filters?.lat) {
      params.append("lat", filters.lat.toString());
    }
    if (filters?.lon) {
      params.append("lon", filters.lon.toString());
    }
    if (filters?.rankBy) {
      params.append("rank_by", filters.rankBy);
    }
    if (filters?.profileId) {
      params.append("profile_id", filters.profileId);
    }
    if (filters?.strategy) {
      params.append("strategy", filters.strategy);
    }
    if (filters?.explain) {
      params.append("explain", filters.explain.toString());
    }
    if (filters?.bookmarkedOnly) {
      params.append("bookmarked_only", "true");
    }
    if (filters?.search && filters.search.trim()) {
      params.append("q", filters.search.trim());
    }

    const response = await fetch(
      `${API_BASE_URL}/events?${params.toString()}`,
      {
        method: "GET",
        headers: {
          "Content-Type": "application/json",
        },
        // Add timeout to prevent hanging requests
        signal: AbortSignal.timeout(30000), // 30 second timeout (increased from 10s)
      }
    );

    if (!response.ok) {
      // Try to get detailed error message from response
      let errorDetail = "";
      try {
        const errorData = await response.json();
        errorDetail = errorData.detail || errorData.message || "";
      } catch {
        // If response is not JSON, try to get text
        try {
          const errorText = await response.text();
          errorDetail = errorText || "";
        } catch {
          // Ignore if we can't read the response
        }
      }
      
      const errorMessage = errorDetail 
        ? `API request failed (${response.status}): ${errorDetail}`
        : `API request failed: ${response.status} ${response.statusText}`;
      
      console.error("Events API error:", {
        status: response.status,
        statusText: response.statusText,
        detail: errorDetail,
        url: `${API_BASE_URL}/events?${params.toString()}`,
      });
      
      throw new Error(errorMessage);
    }

    const apiResponse: ApiEventsResponse = await response.json();

    // Convert API events to frontend format
    const items = apiResponse.items.map(convertApiEventToEventItem);

    return {
      items,
      total: apiResponse.total,
      totalPages: apiResponse.total_pages,
    };
  } catch (error: any) {
    // Handle timeout errors specifically
    if (error.name === 'TimeoutError' || error.message?.includes('timeout') || error.message?.includes('timed out')) {
      console.error("Events API request timed out:", error);
      throw new Error("Request timed out. The server may be slow or unavailable. Please try again.");
    }
    // Handle network errors
    if (error.name === 'TypeError' && error.message?.includes('Failed to fetch')) {
      console.error("Network error fetching events:", error);
      throw new Error("Network error. Please check your connection and ensure the backend server is running.");
    }
    console.error("Error fetching events from API:", error);
    throw error;
  }
}

export async function fetchEventsByIds(eventIds: string[]): Promise<EventItem[]> {
  try {
    if (!eventIds || eventIds.length === 0) {
      return [];
    }

    const params = new URLSearchParams({
      event_ids: eventIds.join(','),
    });

    const response = await fetch(
      `${API_BASE_URL}/events/batch?${params.toString()}`,
      {
        method: "GET",
        headers: {
          "Content-Type": "application/json",
        },
        signal: AbortSignal.timeout(10000), // 10 second timeout
      }
    );

    if (!response.ok) {
      // Log more details for debugging
      const errorText = await response.text().catch(() => '');
      console.error(`Failed to fetch events by IDs: ${response.status} ${response.statusText}`, {
        url: `${API_BASE_URL}/events/batch?${params.toString()}`,
        eventIds,
        errorText
      });
      throw new Error(
        `API request failed: ${response.status} ${response.statusText}`
      );
    }

    const apiEvents: ApiEvent[] = await response.json();
    return apiEvents.map(convertApiEventToEventItem);
  } catch (error: any) {
    // Log detailed error information
    console.error("Error fetching events by IDs:", {
      error: error.message || error,
      eventIds,
      url: `${API_BASE_URL}/events/batch`,
    });
    // Return empty array instead of throwing to prevent breaking the reminder service
    // This allows the reminder service to continue even if some events can't be fetched
    return [];
  }
}

export async function checkBackendHealth(): Promise<boolean> {
  try {
    const response = await fetch(`${API_BASE_URL}/healthz`);
    const data = await response.json();
    return data.ok === true;
  } catch (error) {
    console.error("Backend health check failed:", error);
    return false;
  }
}

// Profile Management APIs
export interface ProfileCreate {
  username?: string;
  email?: string;
}

export interface ProfileResponse {
  id: string;
}

export interface ProfileDetails {
  id: string;
  username: string | null;
  email: string | null;
  first_name: string | null;
  last_name: string | null;
  avatar_url: string | null;
}

export interface Interest {
  id: string;
  slug: string;
  name: string;
  description?: string;
  icon?: string;
  color?: string;
}

export interface InterestPreference {
  slug?: string;
  id?: string;
  weight: number;
}

export interface InterestPreferencesUpdate {
  items: InterestPreference[];
}

export interface UserInterest {
  id: string;
  slug: string;
  name: string;
  weight: number;
}

export interface UserInterestsResponse {
  interests: UserInterest[];
}

export interface OAuthAuthResponse {
  profile_id: string;
  username: string;
  email: string;
  first_name?: string;
  last_name?: string;
  avatar_url?: string;
  is_new_user: boolean;
}

export async function authenticateOAuth(
  provider: "google" | "facebook" | "apple" | "firebase" | "clerk",
  token: string,
  username?: string
): Promise<OAuthAuthResponse> {
  try {
    // Use firebase endpoint for Firebase tokens, clerk endpoint for Clerk tokens, otherwise use provider endpoint
    const endpoint = provider === "firebase" ? "firebase" : provider === "clerk" ? "clerk" : provider;
    const body: any = {
      token,
    };
    
    // For Firebase or Clerk, include username if provided
    if ((provider === "firebase" || provider === "clerk") && username) {
      body.username = username;
    } else if (provider !== "firebase" && provider !== "clerk") {
      body.provider = provider;
    }
    
    const response = await fetch(`${API_BASE_URL}/auth/${endpoint}`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(body),
    });

    if (!response.ok) {
      let errorMessage = `Failed to authenticate with ${provider}: ${response.status} ${response.statusText}`;
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorData.message || errorMessage;
      } catch {
        // If response is not JSON, use status text
        if (response.status === 404) {
          errorMessage = `Authentication endpoint not found. Please check if the backend is running.`;
        } else if (response.status === 401) {
          errorMessage = `Authentication failed. Please check your credentials.`;
        }
      }
      throw new Error(errorMessage);
    }

    return await response.json();
  } catch (error) {
    console.error(`Error authenticating with ${provider}:`, error);
    throw error;
  }
}

export async function getProfile(profileId: string): Promise<ProfileDetails> {
  try {
    const response = await fetch(`${API_BASE_URL}/profiles/${profileId}`);

    if (!response.ok) {
      const error = new Error(
        `Failed to get profile: ${response.status} ${response.statusText}`
      ) as Error & { status?: number };
      error.status = response.status;
      throw error;
    }

    return await response.json();
  } catch (error) {
    // Only log non-404 errors (404 means profile doesn't exist, which is expected)
    if ((error as any)?.status !== 404) {
      console.error("Error getting profile:", error);
    }
    throw error;
  }
}

export async function createProfile(
  profileData?: ProfileCreate
): Promise<ProfileResponse> {
  try {
    const response = await fetch(`${API_BASE_URL}/profiles`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(profileData || {}),
    });

    if (!response.ok) {
      throw new Error(
        `Failed to create profile: ${response.status} ${response.statusText}`
      );
    }

    return await response.json();
  } catch (error) {
    console.error("Error creating profile:", error);
    throw error;
  }
}

export async function getInterests(): Promise<Interest[]> {
  try {
    const response = await fetch(`${API_BASE_URL}/interests`);

    if (!response.ok) {
      throw new Error(
        `Failed to fetch interests: ${response.status} ${response.statusText}`
      );
    }

    return await response.json();
  } catch (error) {
    console.error("Error fetching interests:", error);
    throw error;
  }
}

export async function updateProfileInterests(
  profileId: string,
  preferences: InterestPreferencesUpdate,
  replace: boolean = false
): Promise<void> {
  try {
    const query = replace ? "?replace=true" : "";
    const response = await fetch(
      `${API_BASE_URL}/profiles/${profileId}/interests${query}`,
      {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(preferences),
      }
    );

    if (!response.ok) {
      let detail = "";
      try {
        const data = await response.json();
        detail = data?.detail ? ` - ${JSON.stringify(data.detail)}` : "";
      } catch {
        try {
          const text = await response.text();
          detail = text ? ` - ${text}` : "";
        } catch {
          // ignore
        }
      }
      throw new Error(
        `Failed to update interests: ${response.status} ${response.statusText}${detail}`
      );
    }
  } catch (error) {
    console.error("Error updating interests:", error);
    throw error;
  }
}

export async function getProfileInterests(
  profileId: string
): Promise<UserInterestsResponse> {
  try {
    // Validate profileId format (should be a UUID)
    if (!profileId || typeof profileId !== 'string') {
      throw new Error('Invalid profile ID');
    }

    const response = await fetch(
      `${API_BASE_URL}/profiles/${profileId}/interests`
    );

    if (!response.ok) {
      // For 500 errors, provide more context
      if (response.status === 500) {
        let errorDetail = '';
        try {
          const errorData = await response.json();
          errorDetail = errorData.detail || errorData.message || '';
        } catch {
          // If response is not JSON, use status text
        }
        throw new Error(
          `Server error fetching profile interests: ${response.status} ${response.statusText}${errorDetail ? ` - ${errorDetail}` : ''}`
        );
      }
      // For 404, profile might not exist yet (new user)
      if (response.status === 404) {
        // Return empty interests instead of throwing
        return { interests: [] };
      }
      throw new Error(
        `Failed to fetch profile interests: ${response.status} ${response.statusText}`
      );
    }

    return await response.json();
  } catch (error) {
    console.error("Error fetching profile interests:", error);
    // If it's a network error or 500, return empty interests as fallback
    if (error instanceof TypeError || (error instanceof Error && error.message.includes('500'))) {
      console.warn("Returning empty interests due to error:", error);
      return { interests: [] };
    }
    throw error;
  }
}

// Feedback APIs
export interface FeedbackCreate {
  profile_id: string;
  event_id: string;
  rating: number;
  review_text?: string;
  would_recommend?: boolean;
}

export interface FeedbackResponse {
  id: string;
  profile_id: string;
  event_id: string;
  rating: number;
  review_text?: string;
  would_recommend?: boolean;
  created_at: string;
  updated_at: string;
}

export async function submitFeedback(
  feedbackData: FeedbackCreate
): Promise<FeedbackResponse> {
  try {
    const response = await fetch(`${API_BASE_URL}/feedback`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(feedbackData),
    });

    if (!response.ok) {
      throw new Error(
        `Failed to submit feedback: ${response.status} ${response.statusText}`
      );
    }

    return await response.json();
  } catch (error) {
    console.error("Error submitting feedback:", error);
    throw error;
  }
}

// Get all feedback for a profile
export interface FeedbackItem {
  id: string;
  event_id: string;
  event_title: string;
  rating: number;
  review_text?: string;
  would_recommend?: boolean;
  created_at: string;
  updated_at: string;
}

export interface FeedbackListResponse {
  items: FeedbackItem[];
  total: number;
}

export async function getProfileFeedback(
  profileId: string
): Promise<FeedbackListResponse> {
  try {
    const response = await fetch(
      `${API_BASE_URL}/feedback?profile_id=${profileId}&limit=100`,
      {
        method: "GET",
        headers: {
          "Content-Type": "application/json",
        },
      }
    );

    if (!response.ok) {
      throw new Error(
        `Failed to get feedback: ${response.status} ${response.statusText}`
      );
    }

    return await response.json();
  } catch (error) {
    console.error("Error getting feedback:", error);
    throw error;
  }
}

export async function getUserFeedback(
  profileId: string
): Promise<FeedbackResponse[]> {
  try {
    const response = await fetch(
      `${API_BASE_URL}/feedback?profile_id=${profileId}&limit=100`,
      {
        method: "GET",
        headers: {
          "Content-Type": "application/json",
        },
      }
    );

    if (!response.ok) {
      if (response.status === 404) {
        return [];
      }
      throw new Error(
        `Failed to get user feedback: ${response.status} ${response.statusText}`
      );
    }

    const data = await response.json();
    return data.items || [];
  } catch (error) {
    console.error("Error getting user feedback:", error);
    return [];
  }
}

// Follow/Following APIs
export interface ProfileSummary {
  id: string;
  username: string;
  first_name?: string;
  last_name?: string;
  avatar_url?: string;
  bio?: string;
}

export interface FollowListResponse {
  items: ProfileSummary[];
  total: number;
}

export interface FollowStatus {
  is_following: boolean;
  is_followed_by: boolean;
  is_mutual: boolean;
  has_pending_request?: boolean;
}

export interface FollowRequest {
  request_id: string;
  profile: ProfileSummary;
  status: string;
  created_at?: string;
}

export interface FollowRequestsResponse {
  items: FollowRequest[];
  total: number;
}

export async function followUser(
  profileId: string,
  targetProfileId: string
): Promise<void> {
  try {
    const response = await fetch(
      `${API_BASE_URL}/profiles/${profileId}/follow/${targetProfileId}`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
      }
    );

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(
        errorData.detail || `Failed to follow user: ${response.status} ${response.statusText}`
      );
    }
  } catch (error) {
    console.error("Error following user:", error);
    throw error;
  }
}

export async function approveFollowRequest(
  profileId: string,
  requestId: string
): Promise<void> {
  try {
    const response = await fetch(
      `${API_BASE_URL}/profiles/${profileId}/follow-requests/${requestId}/approve`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
      }
    );

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(
        errorData.detail || `Failed to approve follow request: ${response.status} ${response.statusText}`
      );
    }
  } catch (error) {
    console.error("Error approving follow request:", error);
    throw error;
  }
}

export async function rejectFollowRequest(
  profileId: string,
  requestId: string
): Promise<void> {
  try {
    const response = await fetch(
      `${API_BASE_URL}/profiles/${profileId}/follow-requests/${requestId}/reject`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
      }
    );

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(
        errorData.detail || `Failed to reject follow request: ${response.status} ${response.statusText}`
      );
    }
  } catch (error) {
    console.error("Error rejecting follow request:", error);
    throw error;
  }
}

export async function getFollowRequests(
  profileId: string,
  type: "received" | "sent" = "received"
): Promise<FollowRequestsResponse> {
  try {
    const response = await fetch(
      `${API_BASE_URL}/profiles/${profileId}/follow-requests?type=${type}`,
      {
        method: "GET",
        headers: {
          "Content-Type": "application/json",
        },
      }
    );

    if (!response.ok) {
      throw new Error(
        `Failed to get follow requests: ${response.status} ${response.statusText}`
      );
    }

    return await response.json();
  } catch (error) {
    console.error("Error getting follow requests:", error);
    throw error;
  }
}

export async function unfollowUser(
  profileId: string,
  targetProfileId: string
): Promise<void> {
  try {
    const response = await fetch(
      `${API_BASE_URL}/profiles/${profileId}/follow/${targetProfileId}`,
      {
        method: "DELETE",
        headers: {
          "Content-Type": "application/json",
        },
      }
    );

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(
        errorData.detail || `Failed to unfollow user: ${response.status} ${response.statusText}`
      );
    }
  } catch (error) {
    console.error("Error unfollowing user:", error);
    throw error;
  }
}

export async function getFollowing(
  profileId: string,
  limit: number = 50,
  offset: number = 0
): Promise<FollowListResponse> {
  try {
    const response = await fetch(
      `${API_BASE_URL}/profiles/${profileId}/following?limit=${limit}&offset=${offset}`,
      {
        method: "GET",
        headers: {
          "Content-Type": "application/json",
        },
      }
    );

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(
        errorData.detail || `Failed to get following list: ${response.status} ${response.statusText}`
      );
    }

    return await response.json();
  } catch (error: any) {
    // Handle network errors
    if (error.name === 'TypeError' && error.message?.includes('Failed to fetch')) {
      console.error("Network error getting following list:", error);
      throw new Error("Network error. Please check your connection and ensure the backend server is running.");
    }
    console.error("Error getting following list:", error);
    throw error;
  }
}

export async function getFollowers(
  profileId: string,
  limit: number = 50,
  offset: number = 0
): Promise<FollowListResponse> {
  try {
    const response = await fetch(
      `${API_BASE_URL}/profiles/${profileId}/followers?limit=${limit}&offset=${offset}`,
      {
        method: "GET",
        headers: {
          "Content-Type": "application/json",
        },
      }
    );

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(
        errorData.detail || `Failed to get followers list: ${response.status} ${response.statusText}`
      );
    }

    return await response.json();
  } catch (error: any) {
    // Handle network errors
    if (error.name === 'TypeError' && error.message?.includes('Failed to fetch')) {
      console.error("Network error getting followers list:", error);
      throw new Error("Network error. Please check your connection and ensure the backend server is running.");
    }
    console.error("Error getting followers list:", error);
    throw error;
  }
}

export async function getFollowStatus(
  profileId: string,
  targetProfileId: string
): Promise<FollowStatus> {
  try {
    const response = await fetch(
      `${API_BASE_URL}/profiles/${profileId}/follow-status/${targetProfileId}`
    );

    if (!response.ok) {
      throw new Error(
        `Failed to get follow status: ${response.status} ${response.statusText}`
      );
    }

    return await response.json();
  } catch (error) {
    console.error("Error getting follow status:", error);
    throw error;
  }
}

export async function searchUsers(
  query: string,
  profileId?: string,
  limit: number = 20
): Promise<FollowListResponse> {
  try {
    // Validate query before making request
    const trimmedQuery = query?.trim() || "";
    if (trimmedQuery.length < 1) {
      return { items: [], total: 0 };
    }

    const headers: HeadersInit = {
      "Content-Type": "application/json",
    };

    // Include profile ID in header to exclude current user from results
    // Note: Backend expects x-profile-id header (lowercase with hyphens)
    if (profileId) {
      headers["x-profile-id"] = profileId;
    }

    const response = await fetch(
      `${API_BASE_URL}/profiles/search?q=${encodeURIComponent(trimmedQuery)}&limit=${limit}`,
      {
        method: "GET",
        headers,
      }
    );

    if (!response.ok) {
      // Try to get error details from response
      let errorMessage = `Failed to search users: ${response.status} ${response.statusText}`;
      try {
        const errorData = await response.json();
        if (errorData.detail) {
          if (Array.isArray(errorData.detail)) {
            errorMessage = errorData.detail.map((e: any) => e.msg || e).join(", ");
          } else {
            errorMessage = errorData.detail;
          }
        }
      } catch {
        // If response is not JSON, use status text
      }
      
      // Don't throw error for validation errors (422) with empty query - just return empty results
      if (response.status === 422 && trimmedQuery.length < 1) {
        return { items: [], total: 0 };
      }
      
      throw new Error(errorMessage);
    }

    return await response.json();
  } catch (error: any) {
    // Handle network errors
    if (error.name === 'TypeError' && error.message?.includes('Failed to fetch')) {
      console.error("Network error searching users:", error);
      throw new Error("Network error. Please check your connection and ensure the backend server is running.");
    }
    console.error("Error searching users:", error);
    throw error;
  }
}

// User Activity APIs
export interface UserActivity {
  profile_id: string;
  bookmarked: any[];
  interested: any[];
  attending: any[];
  attended: any[];
}

export async function getUserActivity(profileId: string): Promise<UserActivity> {
  try {
    const response = await fetch(`${API_BASE_URL}/profiles/${profileId}/activity`, {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
      },
    });

    if (!response.ok) {
      throw new Error(
        `Failed to get user activity: ${response.status} ${response.statusText}`
      );
    }

    return await response.json();
  } catch (error) {
    console.error("Error getting user activity:", error);
    throw error;
  }
}

export async function addBookmark(
  profileId: string,
  eventId: string
): Promise<void> {
  try {
    const response = await fetch(
      `${API_BASE_URL}/profiles/${profileId}/bookmarks/${eventId}`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
      }
    );

    if (!response.ok) {
      throw new Error(
        `Failed to bookmark event: ${response.status} ${response.statusText}`
      );
    }
  } catch (error) {
    console.error("Error bookmarking event:", error);
    throw error;
  }
}

export async function removeBookmark(
  profileId: string,
  eventId: string
): Promise<void> {
  try {
    const response = await fetch(
      `${API_BASE_URL}/profiles/${profileId}/bookmarks/${eventId}`,
      {
        method: "DELETE",
        headers: {
          "Content-Type": "application/json",
        },
      }
    );

    if (!response.ok) {
      throw new Error(
        `Failed to remove bookmark: ${response.status} ${response.statusText}`
      );
    }
  } catch (error) {
    console.error("Error removing bookmark:", error);
    throw error;
  }
}

export async function setAttendance(
  profileId: string,
  eventId: string,
  status: "interested" | "attending" | "attended"
): Promise<void> {
  try {
    const response = await fetch(
      `${API_BASE_URL}/profiles/${profileId}/attendance/${eventId}?status=${status}`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
      }
    );

    if (!response.ok) {
      throw new Error(
        `Failed to set attendance: ${response.status} ${response.statusText}`
      );
    }
  } catch (error) {
    console.error("Error setting attendance:", error);
    throw error;
  }
}

export async function removeAttendance(
  profileId: string,
  eventId: string
): Promise<void> {
  try {
    const response = await fetch(
      `${API_BASE_URL}/profiles/${profileId}/attendance/${eventId}`,
      {
        method: "DELETE",
        headers: {
          "Content-Type": "application/json",
        },
      }
    );

    if (!response.ok) {
      throw new Error(
        `Failed to remove attendance: ${response.status} ${response.statusText}`
      );
    }
  } catch (error) {
    console.error("Error removing attendance:", error);
    throw error;
  }
}

export async function getAttendanceStatus(
  profileId: string,
  eventId: string
): Promise<'interested' | 'attending' | 'attended' | null> {
  try {
    if (!profileId || !eventId) return null;

    const activity = await getUserActivity(profileId);
    
    // Check which list the event is in
    if (activity.attended.some((e: any) => e.id === eventId)) return 'attended';
    if (activity.attending.some((e: any) => e.id === eventId)) return 'attending';
    if (activity.interested.some((e: any) => e.id === eventId)) return 'interested';
    
    return null;
  } catch (error) {
    console.error('Error getting attendance status:', error);
    return null;
  }
}

// Reminders APIs
export interface Reminder {
  id: string;
  profile_id: string;
  event_id: string;
  reminder_minutes: number;
  notified: boolean;
  created_at: string;
  updated_at: string;
}

export async function addReminder(
  profileId: string,
  eventId: string,
  reminderMinutes: number = 60
): Promise<Reminder> {
  try {
    const response = await fetch(
      `${API_BASE_URL}/profiles/${profileId}/reminders/${eventId}`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ reminder_minutes: reminderMinutes }),
      }
    );

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(
        errorData.detail || `Failed to add reminder: ${response.status} ${response.statusText}`
      );
    }

    return await response.json();
  } catch (error) {
    console.error("Error adding reminder:", error);
    throw error;
  }
}

export async function removeReminder(
  profileId: string,
  eventId: string
): Promise<void> {
  try {
    const response = await fetch(
      `${API_BASE_URL}/profiles/${profileId}/reminders/${eventId}`,
      {
        method: "DELETE",
        headers: {
          "Content-Type": "application/json",
        },
      }
    );

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(
        errorData.detail || `Failed to remove reminder: ${response.status} ${response.statusText}`
      );
    }
  } catch (error) {
    console.error("Error removing reminder:", error);
    throw error;
  }
}

export async function checkReminderStatus(
  profileId: string,
  eventId: string
): Promise<Reminder | null> {
  try {
    if (!profileId || !eventId) {
      return null;
    }

    const response = await fetch(
      `${API_BASE_URL}/profiles/${profileId}/reminders/${eventId}`,
      {
        method: "GET",
        headers: {
          "Content-Type": "application/json",
        },
      }
    );

    if (!response.ok) {
      // 404 is expected when no reminder exists - this is normal, not an error
      if (response.status === 404) {
        return null;
      }
      // Only log non-404 errors as warnings
      if (response.status !== 404) {
        console.warn(`Failed to check reminder status: ${response.status} ${response.statusText}`);
      }
      return null;
    }

    return await response.json();
  } catch (error) {
    // Network errors are OK - just return null
    // Don't log as error since 404s are expected
    if (error instanceof TypeError) {
      // Network error - silently return null
      return null;
    }
    console.error("Error checking reminder status:", error);
    return null;
  }
}

export async function getUserReminders(
  profileId: string
): Promise<Reminder[]> {
  try {
    if (!profileId) {
      return [];
    }

    const response = await fetch(
      `${API_BASE_URL}/profiles/${profileId}/reminders`,
      {
        method: "GET",
        headers: {
          "Content-Type": "application/json",
        },
      }
    );

    if (!response.ok) {
      // For 404, return empty array (no reminders yet)
      if (response.status === 404) {
        return [];
      }
      const errorData = await response.json().catch(() => ({}));
      throw new Error(
        errorData.detail || `Failed to get reminders: ${response.status} ${response.statusText}`
      );
    }

    return await response.json();
  } catch (error) {
    console.error("Error getting reminders:", error);
    // Return empty array on error instead of throwing
    return [];
  }
}

export async function checkBookmarkStatus(
  profileId: string,
  eventId: string
): Promise<boolean> {
  try {
    // Don't make request if profileId or eventId is invalid
    if (!profileId || !eventId) {
      return false;
    }

    const response = await fetch(
      `${API_BASE_URL}/profiles/${profileId}/bookmarks/${eventId}`,
      {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      }
    );

    if (!response.ok) {
      // If profile doesn't exist or other error, return false
      if (response.status === 404) {
        return false;
      }
      // Don't throw error, just return false for any other error
      console.warn(`Failed to check bookmark status: ${response.status} ${response.statusText}`);
      return false;
    }

    const data = await response.json();
    return data.is_bookmarked || false;
  } catch (error) {
    // Silently fail - don't log network errors as they're expected when backend is unavailable
    // Only log unexpected errors
    if (error instanceof TypeError && error.message.includes('fetch')) {
      // Network error - backend might be unavailable
      console.warn('Backend unavailable for bookmark check');
    } else {
      console.error('Error checking bookmark status:', error);
    }
    return false;
  }
}
