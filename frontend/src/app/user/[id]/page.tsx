'use client';

import { useState, useEffect } from 'react';
import { useParams, useRouter } from 'next/navigation';
import { useProfile } from '@/contexts/profile-context';
import { getProfile, getUserActivity, getFollowStatus, FollowStatus } from '@/lib/api';
import { ErrorState } from '@/components/error-state';
import { Loader2, User, Calendar, Bookmark, Home, ArrowLeft } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Avatar, AvatarFallback } from '@/components/ui/avatar';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { FollowButton } from '@/components/follow-button';
import Link from 'next/link';

interface ProfileData {
  id: string;
  username: string;
  first_name?: string;
  last_name?: string;
  email?: string;
  bio?: string;
  avatar_url?: string;
}

interface Event {
  id: string;
  title: string;
  start_at: string;
  end_at: string;
  url?: string;
  category?: string;
  venue_name?: string;
  city?: string;
  state?: string;
}

interface UserActivityData {
  profile_id: string;
  bookmarked: Event[];
  interested: Event[];
  attending: Event[];
  attended: Event[];
}

export default function UserProfilePage() {
  const params = useParams();
  const router = useRouter();
  const { profileId: currentUserId } = useProfile();
  const userId = params.id as string;

  const [profile, setProfile] = useState<ProfileData | null>(null);
  const [activity, setActivity] = useState<UserActivityData | null>(null);
  const [followStatus, setFollowStatus] = useState<FollowStatus | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<'collections' | 'future' | 'past'>('collections');

  useEffect(() => {
    const loadUserProfile = async () => {
      try {
        setIsLoading(true);
        setError(null);

        // Validate userId format
        if (!userId || !/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(userId)) {
          setError('Invalid user ID');
          setIsLoading(false);
          return;
        }

        const [profileData, followStatusData] = await Promise.all([
          getProfile(userId),
          currentUserId ? getFollowStatus(currentUserId, userId) : Promise.resolve(null),
        ]);

        const sanitizedProfile: ProfileData = {
          id: profileData.id,
          username: profileData.username ?? 'Unknown user',
          first_name: profileData.first_name ?? undefined,
          last_name: profileData.last_name ?? undefined,
          email: profileData.email ?? undefined,
          bio: (profileData as any)?.bio ?? undefined,
          avatar_url: profileData.avatar_url ?? undefined,
        };

        setProfile(sanitizedProfile);
        setFollowStatus(followStatusData);

        // Only load activity if following (approved)
        if (followStatusData?.is_following) {
          const activityData = await getUserActivity(userId);
          setActivity(activityData);
        }
      } catch (err: any) {
        console.error('Failed to load user profile:', err);
        if (err.status === 404) {
          setError('User not found');
        } else if (err.message?.includes('Failed to fetch')) {
          setError('Network error. Please check your connection.');
        } else {
          setError(err.message || 'Failed to load user profile');
        }
      } finally {
        setIsLoading(false);
      }
    };

    loadUserProfile();
  }, [userId, currentUserId]);

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
      hour: 'numeric',
      minute: '2-digit',
    });
  };

  const renderEventList = (events: Event[], emptyMessage: string) => {
    if (events.length === 0) {
      return (
        <div className="text-center py-12">
          <Calendar className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
          <p className="text-muted-foreground">{emptyMessage}</p>
        </div>
      );
    }

    return (
      <div className="grid gap-4">
        {events.map((event) => (
          <div
            key={event.id}
            className="p-4 border rounded-lg hover:bg-accent/50 transition-colors"
          >
            <h3 className="font-semibold mb-2">{event.title}</h3>
            <div className="text-sm text-muted-foreground space-y-1">
              <p>
                <Calendar className="inline h-3 w-3 mr-1" />
                {formatDate(event.start_at)}
              </p>
              {event.venue_name && (
                <p>
                  📍 {event.venue_name}
                  {event.city && `, ${event.city}`}
                  {event.state && `, ${event.state}`}
                </p>
              )}
              {event.category && (
                <p className="text-xs">
                  <span className="px-2 py-1 rounded bg-primary/10 text-primary">
                    {event.category}
                  </span>
                </p>
              )}
            </div>
            {event.url && (
              <a
                href={event.url}
                target="_blank"
                rel="noopener noreferrer"
                className="text-sm text-primary hover:underline mt-2 inline-block"
              >
                View Event →
              </a>
            )}
          </div>
        ))}
      </div>
    );
  };

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <Loader2 className="h-8 w-8 animate-spin text-[var(--brand)]" />
      </div>
    );
  }

  if (error || !profile) {
    return (
      <div className="min-h-screen flex items-center justify-center px-4">
        <ErrorState
          title="Failed to Load Profile"
          description={error || 'Profile not found'}
        />
      </div>
    );
  }

  const isOwnProfile = currentUserId === userId;
  const canViewActivity = isOwnProfile || followStatus?.is_following;

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8">
      <div className="mb-8">
        <div className="flex items-center justify-between mb-4">
          <Button variant="ghost" onClick={() => router.back()} className="flex items-center gap-2">
            <ArrowLeft className="h-4 w-4" />
            Back
          </Button>
          <Button variant="outline" asChild>
            <Link href="/" className="flex items-center gap-2">
              <Home className="h-4 w-4" />
              Home
            </Link>
          </Button>
        </div>

        <div className="flex items-start gap-6">
          <Avatar className="h-24 w-24">
            <AvatarFallback className="bg-[var(--brand)] text-white text-2xl">
              {profile.username.charAt(0).toUpperCase()}
            </AvatarFallback>
          </Avatar>

          <div className="flex-1">
            <h1 className="text-3xl font-bold text-[var(--fg)] mb-2">{profile.username}</h1>
            {profile.first_name && profile.last_name && (
              <p className="text-lg text-muted-foreground mb-2">
                {profile.first_name} {profile.last_name}
              </p>
            )}
            {profile.bio && (
              <p className="text-muted-foreground mb-4">{profile.bio}</p>
            )}
            {!isOwnProfile && currentUserId && (
              <FollowButton targetProfileId={userId} />
            )}
          </div>
        </div>
      </div>

      {!canViewActivity ? (
        <div className="text-center py-12 border rounded-lg">
          <User className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
          <h3 className="text-lg font-semibold mb-2">Private Profile</h3>
          <p className="text-muted-foreground mb-4">
            Follow this user to see their collections and events
          </p>
          {currentUserId && (
            <FollowButton targetProfileId={userId} variant="default" />
          )}
        </div>
      ) : (
        <Tabs value={activeTab} onValueChange={(v) => setActiveTab(v as any)} className="w-full">
          <TabsList className="grid w-full grid-cols-3 bg-black rounded-lg p-1">
            <TabsTrigger 
              value="collections"
              className="text-white data-[state=active]:bg-white data-[state=active]:text-black"
            >
              <Bookmark className="h-4 w-4 mr-2" />
              Collections{activity?.bookmarked && activity.bookmarked.length > 0 ? ` (${activity.bookmarked.length})` : ''}
            </TabsTrigger>
            <TabsTrigger 
              value="future"
              className="text-white data-[state=active]:bg-white data-[state=active]:text-black"
            >
              <Calendar className="h-4 w-4 mr-2" />
              Future Events{activity?.attending && activity.attending.length > 0 ? ` (${activity.attending.length})` : ''}
            </TabsTrigger>
            <TabsTrigger 
              value="past"
              className="text-white data-[state=active]:bg-white data-[state=active]:text-black"
            >
              <Calendar className="h-4 w-4 mr-2" />
              Past Events{activity?.attended && activity.attended.length > 0 ? ` (${activity.attended.length})` : ''}
            </TabsTrigger>
          </TabsList>

          <TabsContent value="collections" className="mt-6">
            {renderEventList(
              activity?.bookmarked || [],
              'No bookmarked events'
            )}
          </TabsContent>

          <TabsContent value="future" className="mt-6">
            {renderEventList(
              activity?.attending || [],
              'No upcoming events'
            )}
          </TabsContent>

          <TabsContent value="past" className="mt-6">
            {renderEventList(
              activity?.attended || [],
              'No past events'
            )}
          </TabsContent>
        </Tabs>
      )}
    </div>
  );
}



