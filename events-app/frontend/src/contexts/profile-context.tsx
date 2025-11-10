'use client';

import { createContext, useContext, useEffect, useState, ReactNode, useCallback } from 'react';
import { createProfile, getProfileInterests, updateProfileInterests, getInterests, Interest, UserInterest, InterestPreference } from '@/lib/api';

interface ProfileContextType {
  profileId: string | null;
  interests: Interest[];
  userInterests: UserInterest[];
  isLoading: boolean;
  error: string | null;
  updateInterests: (preferences: InterestPreference[]) => Promise<void>;
  refreshInterests: () => Promise<void>;
  initializeProfile: () => Promise<void>;
}

const ProfileContext = createContext<ProfileContextType | undefined>(undefined);

export function ProfileProvider({ children }: { children: ReactNode }) {
  const [profileId, setProfileId] = useState<string | null>(null);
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
        // Load interests and user preferences
        await Promise.all([
          loadInterests(),
          loadUserInterests(storedProfileId)
        ]);
      } else {
        // Create new profile
        const profile = await createProfile();
        setProfileId(profile.id);
        localStorage.setItem('profile_id', profile.id);
        
        // Load interests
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

  return (
    <ProfileContext.Provider
      value={{
        profileId,
        interests,
        userInterests,
        isLoading,
        error,
        updateInterests,
        refreshInterests,
        initializeProfile,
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
