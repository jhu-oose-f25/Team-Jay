'use client';

import { createContext, useContext, useEffect, useState, ReactNode, useCallback } from 'react';
import { createProfile, getProfileInterests, updateProfileInterests, getInterests, Interest, UserInterest, InterestPreference, getProfile, ProfileDetails } from '@/lib/api';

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
    } catch (err) {
      console.error('Failed to load user interests:', err);
      // Don't set error here as user might not have set preferences yet
    }
  }, []);

  const initializeProfile = useCallback(async () => {
    if (!isClient) return; // Only run on client side
    
    try {
      setIsLoading(true);
      setError(null);

      // Check if profile exists in localStorage
      const storedProfileId = localStorage.getItem('profile_id');
      
      if (storedProfileId) {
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
  }, [isClient, loadInterests, loadUserInterests]);

  // Set client flag when component mounts
  useEffect(() => {
    setIsClient(true);
  }, []);

  // Initialize profile on first load
  useEffect(() => {
    initializeProfile();
  }, [initializeProfile]);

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
