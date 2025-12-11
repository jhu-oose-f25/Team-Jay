'use client';

import { createContext, useContext, useEffect, useState, ReactNode, useCallback } from 'react';
import { createProfile, getProfileInterests, updateProfileInterests, getInterests, Interest, UserInterest, InterestPreference, getProfile, ProfileDetails } from '@/lib/api';
import { startReminderService, requestNotificationPermission } from '@/lib/notifications';
import { initializeSession, isSessionExpired, updateLastActivity, clearLastActivity } from '@/lib/auth-session';
import { signOutUser } from '@/lib/firebase-auth-email';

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

  const clearProfile = useCallback(() => {
    setProfileId(null);
    setProfile(null);
    setUserInterests([]);
    setError(null);
    localStorage.removeItem('profile_id');
    clearLastActivity(); // Clear session tracking on logout
  }, []);

  const initializeProfile = useCallback(async () => {
    if (!isClient) return; // Only run on client side
    
    try {
      setIsLoading(true);
      setError(null);

      // Check if profile exists in localStorage
      const storedProfileId = localStorage.getItem('profile_id');
      
      if (storedProfileId) {
        // Check if session has expired (3 days of inactivity)
        if (isSessionExpired()) {
          console.log('Session expired due to inactivity. Logging out...');
          // Auto-logout: clear profile and session
          clearProfile();
          clearLastActivity();
          // Sign out from Firebase if enabled
          try {
            await signOutUser();
          } catch (err) {
            // Firebase might not be enabled, ignore error
            console.warn('Could not sign out from Firebase:', err);
          }
          return; // Stop initialization, user needs to log in again
        }
        
        // Session is valid, update last activity
        updateLastActivity();
        
        setProfileId(storedProfileId);
        let validProfileId: string | null = storedProfileId;
        // Load profile details, interests and user preferences
        try {
          const profileData = await getProfile(storedProfileId);
          setProfile(profileData);
        } catch (err: any) {
          // If profile doesn't exist (404), clear invalid profile ID from localStorage
          if (err?.status === 404 || err?.message?.includes('404') || err?.message?.includes('Not Found')) {
            // Profile doesn't exist - silently clear invalid profile ID
            localStorage.removeItem('profile_id');
            setProfileId(null);
            validProfileId = null; // Don't try to load user interests for invalid profile
          } else {
            console.error('Failed to load profile details:', err);
          }
          // Continue without profile details
        }
        
        // Load interests and user preferences (only if profile is valid)
        if (validProfileId) {
          await Promise.all([
            loadInterests(),
            loadUserInterests(validProfileId)
          ]);
        } else {
          await loadInterests();
        }
      } else {
        // Don't auto-create profile - user must sign up/login
        // Just load interests for the app
        await loadInterests();
      }
    } catch (err) {
      console.error('Failed to initialize profile:', err);
      setError('Failed to initialize profile. Please refresh the page.');
    } finally {
      setIsLoading(false);
    }
  }, [isClient, loadInterests, loadUserInterests, clearProfile]);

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

  // Periodic session expiry check (every 5 minutes)
  useEffect(() => {
    if (!profileId || !isClient) return;

    const checkSessionExpiry = () => {
      if (isSessionExpired()) {
        console.log('Session expired. Logging out...');
        clearProfile();
        clearLastActivity();
        // Sign out from Firebase if enabled
        signOutUser().catch(err => {
          console.warn('Could not sign out from Firebase:', err);
        });
        // Redirect to login page
        if (typeof window !== 'undefined') {
          window.location.href = '/login';
        }
      }
    };

    // Check immediately
    checkSessionExpiry();

    // Check every 5 minutes
    const interval = setInterval(checkSessionExpiry, 5 * 60 * 1000);

    return () => clearInterval(interval);
  }, [profileId, isClient, clearProfile]);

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
