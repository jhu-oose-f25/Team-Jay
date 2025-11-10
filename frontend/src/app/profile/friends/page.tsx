'use client';

import { useState, useEffect } from 'react';
import Link from 'next/link';
import { useProfile } from '@/contexts/profile-context';
import { getFollowing, getFollowers } from '@/lib/api';
import { ProfileSummary } from '@/lib/api';
import { ErrorState } from '@/components/error-state';
import { Loader2, Users, UserPlus, Home } from 'lucide-react';
import { Avatar, AvatarFallback } from '@/components/ui/avatar';
import { Button } from '@/components/ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { FollowButton } from '@/components/follow-button';

export default function FriendsPage() {
  const { profileId } = useProfile();
  const [following, setFollowing] = useState<ProfileSummary[]>([]);
  const [followers, setFollowers] = useState<ProfileSummary[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<'following' | 'followers'>('following');

  useEffect(() => {
    if (!profileId) {
      setError('Please log in to view your friends');
      setIsLoading(false);
      return;
    }

    const loadFriends = async () => {
      try {
        setIsLoading(true);
        setError(null);
        
        const [followingData, followersData] = await Promise.all([
          getFollowing(profileId),
          getFollowers(profileId),
        ]);

        setFollowing(followingData.items);
        setFollowers(followersData.items);
      } catch (err: any) {
        console.error('Failed to load friends:', err);
        setError(err.message || 'Failed to load your friends');
      } finally {
        setIsLoading(false);
      }
    };

    loadFriends();
  }, [profileId]);

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <Loader2 className="h-8 w-8 animate-spin text-[var(--brand)]" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8">
        <ErrorState title="Error Loading Friends" description={error} />
      </div>
    );
  }

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8">
      <div className="mb-8">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-3">
            <Users className="h-6 w-6 text-[var(--brand)]" />
            <h1 className="text-3xl font-bold text-[var(--fg)]">Friends</h1>
          </div>
          <Button variant="outline" asChild>
            <Link href="/" className="flex items-center gap-2">
              <Home className="h-4 w-4" />
              Back to Home
            </Link>
          </Button>
        </div>
        <p className="text-muted-foreground">
          Manage your following and followers
        </p>
      </div>

      <Tabs value={activeTab} onValueChange={(v) => setActiveTab(v as 'following' | 'followers')} className="w-full">
        <TabsList className="grid w-full grid-cols-2">
          <TabsTrigger value="following">
            Following ({following.length})
          </TabsTrigger>
          <TabsTrigger value="followers">
            Followers ({followers.length})
          </TabsTrigger>
        </TabsList>

        <TabsContent value="following" className="mt-6">
          {following.length === 0 ? (
            <div className="text-center py-12">
              <UserPlus className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
              <h3 className="text-lg font-semibold mb-2">Not following anyone</h3>
              <p className="text-muted-foreground">
                Start following users to see their activity
              </p>
            </div>
          ) : (
            <div className="grid gap-4">
              {following.map((user) => (
                <div
                  key={user.id}
                  className="flex items-center justify-between p-4 border rounded-lg hover:bg-accent/50 transition-colors"
                >
                  <div className="flex items-center gap-3">
                    <Avatar className="h-10 w-10">
                      <AvatarFallback className="bg-[var(--brand)] text-white">
                        {user.username.charAt(0).toUpperCase()}
                      </AvatarFallback>
                    </Avatar>
                    <div>
                      <p className="font-medium">{user.username}</p>
                      {user.first_name && user.last_name && (
                        <p className="text-sm text-muted-foreground">
                          {user.first_name} {user.last_name}
                        </p>
                      )}
                    </div>
                  </div>
                  {profileId && (
                    <FollowButton
                      targetProfileId={user.id}
                    />
                  )}
                </div>
              ))}
            </div>
          )}
        </TabsContent>

        <TabsContent value="followers" className="mt-6">
          {followers.length === 0 ? (
            <div className="text-center py-12">
              <Users className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
              <h3 className="text-lg font-semibold mb-2">No followers</h3>
              <p className="text-muted-foreground">
                Users who follow you will appear here
              </p>
            </div>
          ) : (
            <div className="grid gap-4">
              {followers.map((user) => (
                <div
                  key={user.id}
                  className="flex items-center justify-between p-4 border rounded-lg hover:bg-accent/50 transition-colors"
                >
                  <div className="flex items-center gap-3">
                    <Avatar className="h-10 w-10">
                      <AvatarFallback className="bg-[var(--brand)] text-white">
                        {user.username.charAt(0).toUpperCase()}
                      </AvatarFallback>
                    </Avatar>
                    <div>
                      <p className="font-medium">{user.username}</p>
                      {user.first_name && user.last_name && (
                        <p className="text-sm text-muted-foreground">
                          {user.first_name} {user.last_name}
                        </p>
                      )}
                    </div>
                  </div>
                  {profileId && (
                    <FollowButton
                      targetProfileId={user.id}
                    />
                  )}
                </div>
              ))}
            </div>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
}

