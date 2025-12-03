'use client';

import { createContext, useContext, useEffect, useState, ReactNode, useCallback } from 'react';
import { createProfile, getProfileInterests, updateProfileInterests, getInterests, Interest, UserInterest, InterestPreference, getProfile, ProfileDetails } from '@/lib/api';
import { useUser, useAuth } from '@clerk/nextjs';
import { authenticateWithBackend } from '@/lib/clerk-auth';
import { startReminderService, requestNotificationPermission } from '@/lib/notifications';

interface ProfileContextType {
  profileId: string | null;
  profile: ProfileDetails | null;
  interests: Interest[];
  userInterests: UserInterest[];
  isLoading: boolean;
  error: string | null;
  updateInterests: (preferences: InterestPreference[]) => Promise<void>;
  refreshInterests: () => Promise<void>;
  initializeProfile: () => Promise<void>;
  clearProfile: () => void;
}

const ProfileContext = createContext<ProfileContextType | undefined>(undefined);

export function ProfileProvider({ children }: { children: ReactNode }) {
  const [profileId, setProfileId] = useState<string | null>(null);
  const [profile, setProfile] = useState<ProfileDetails | null>(null);
  const [interests, setInterests] = useState<Interest[]>([]);
  const [userInterests, setUserInterests] = useState<UserInterest[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [isClient, setIsClient] = useState(false);
  const { user, isLoaded: isUserLoaded } = useUser();
  const { getToken } = useAuth();

  const loadInterests = useCallback(async () => {
    try {
      const interestsData = await getInterests();
      setInterests(interestsData);
    } catch (err) {
      console.error('Failed to load interests:', err);
      setError('Failed to load interests.');
    }
  }, []);

  const loadUserInterests = useCallback(async (pid: string) => {
    try {
      const userInterestsData = await getProfileInterests(pid);
      setUserInterests(userInterestsData.interests);
    } catch (err: any) {
      console.error('Failed to load user interests:', err);
      // If it's a 404 or 500, the profile might not exist yet or there's a server error
      // Don't set error here as user might not have set preferences yet
      // For 500 errors, it might be a temporary server issue, so we'll just log it
      if (err?.message?.includes('500') || err?.message?.includes('Internal Server Error')) {
        console.warn('Server error loading interests - profile may not be fully initialized yet');
        // Return empty interests array as fallback
        setUserInterests([]);
      } else {
        // For other errors, also set empty array as fallback
        setUserInterests([]);
      }
    }
  }, []);

  const initializeProfile = useCallback(async () => {
    if (!isClient) return; // Only run on client side
    
    try {
      setIsLoading(true);
      setError(null);

      // Wait for Clerk to load
      if (!isUserLoaded) {
        return;
      }

      // If user is authenticated with Clerk, authenticate with backend
      if (user) {
        try {
          const token = await getToken();
          if (token) {
            const result = await authenticateWithBackend(token);
            const storedProfileId = result.profileId;
          
          if (storedProfileId) {
            setProfileId(storedProfileId);
            localStorage.setItem('profile_id', storedProfileId);
            
            // Load profile details, interests and user preferences
            try {
              const profileData = await getProfile(storedProfileId);
              setProfile(profileData);
            } catch (err: any) {
              console.error('Failed to load profile details:', err);
            }
            
            // Load interests and user preferences
            await Promise.all([
              loadInterests(),
              loadUserInterests(storedProfileId)
            ]);
          } else {
            await loadInterests();
          }
          } else {
            await loadInterests();
          }
        } catch (err) {
          console.error('Failed to authenticate with backend:', err);
          // Fall back to localStorage check
          const storedProfileId = localStorage.getItem('profile_id');
          if (storedProfileId) {
            setProfileId(storedProfileId);
            await loadInterests();
          } else {
            await loadInterests();
          }
        }
      } else {
        // No Clerk user - clear any stale profile data
        // Don't load profiles from localStorage if user is not authenticated with Clerk
        localStorage.removeItem('profile_id');
        setProfileId(null);
        setProfile(null);
        await loadInterests();
      }
    } catch (err) {
      console.error('Failed to initialize profile:', err);
      setError('Failed to initialize profile. Please refresh the page.');
    } finally {
      setIsLoading(false);
    }
  }, [isClient, isUserLoaded, user, getToken, loadInterests, loadUserInterests]);

  // Set client flag when component mounts
  useEffect(() => {
    setIsClient(true);
  }, []);

  // Initialize profile on first load
  useEffect(() => {
    initializeProfile();
  }, [initializeProfile]);

  // Start reminder service when profile is loaded
  useEffect(() => {
    if (!profileId || !isClient) return;

    // Request notification permission when user logs in
    requestNotificationPermission().catch(err => {
      console.warn('Failed to request notification permission:', err);
    });

    // Start the reminder checking service
    const cleanup = startReminderService(profileId);

    // Cleanup on unmount or profile change
    return cleanup;
  }, [profileId, isClient]);

  const updateInterests = async (preferences: InterestPreference[]) => {
    if (!profileId) {
      throw new Error('No profile ID available');
    }

    try {
      setError(null);
      const payload: InterestPreference[] = preferences.map(pref => ({
        slug: pref.slug || undefined,
        id: pref.id,
        weight: pref.weight,
      }));

      await updateProfileInterests(
        profileId,
        {
          items: payload,
        },
        true
      );
      
      // Refresh user interests
      await loadUserInterests(profileId);
    } catch (err) {
      console.error('Failed to update interests:', err);
      setError('Failed to update interests. Please try again.');
      throw err;
    }
  };

  const refreshInterests = async () => {
    if (profileId) {
      await loadUserInterests(profileId);
    }
  };

  const clearProfile = useCallback(() => {
    setProfileId(null);
    setProfile(null);
    setUserInterests([]);
    setError(null);
    localStorage.removeItem('profile_id');
  }, []);

  return (
    <ProfileContext.Provider
      value={{
        profileId,
        profile,
        interests,
        userInterests,
        isLoading,
        error,
        updateInterests,
        refreshInterests,
        initializeProfile,
        clearProfile,
      }}
    >
      {children}
    </ProfileContext.Provider>
  );
}

export function useProfile() {
  const context = useContext(ProfileContext);
  if (context === undefined) {
    throw new Error('useProfile must be used within a ProfileProvider');
  }
  return context;
}
