'use client';

import { useState, useEffect, useCallback } from 'react';
import Link from 'next/link';
import { useProfile } from '@/contexts/profile-context';
import { getFollowing, getFollowers, searchUsers, getFollowRequests, approveFollowRequest, rejectFollowRequest, FollowRequest } from '@/lib/api';
import { ProfileSummary } from '@/lib/api';
import { ErrorState } from '@/components/error-state';
import { Loader2, Users, UserPlus, Home, Search, X } from 'lucide-react';
import { Avatar, AvatarFallback } from '@/components/ui/avatar';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { FollowButton } from '@/components/follow-button';

export default function FriendsPage() {
  const { profileId } = useProfile();
  const [following, setFollowing] = useState<ProfileSummary[]>([]);
  const [followers, setFollowers] = useState<ProfileSummary[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<'following' | 'followers' | 'search' | 'requests'>('following');
  
  // Follow requests state
  const [receivedRequests, setReceivedRequests] = useState<FollowRequest[]>([]);
  const [sentRequests, setSentRequests] = useState<FollowRequest[]>([]);
  const [isLoadingRequests, setIsLoadingRequests] = useState(false);
  
  // Search state
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState<ProfileSummary[]>([]);
  const [isSearching, setIsSearching] = useState(false);
  const [searchError, setSearchError] = useState<string | null>(null);

  const loadFollowRequests = useCallback(async () => {
    if (!profileId) return;

    // Validate profileId format (should be UUID)
    if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(profileId)) {
      return;
    }

    try {
      setIsLoadingRequests(true);
      const [received, sent] = await Promise.all([
        getFollowRequests(profileId, 'received'),
        getFollowRequests(profileId, 'sent'),
      ]);

      setReceivedRequests(received.items || []);
      setSentRequests(sent.items || []);
    } catch (err) {
      console.error('Failed to load follow requests:', err);
    } finally {
      setIsLoadingRequests(false);
    }
  }, [profileId]);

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
        
        // Validate profileId format (should be UUID)
        if (!profileId || !/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(profileId)) {
          setError('Invalid profile ID. Please log in again.');
          setIsLoading(false);
          return;
        }
        
        const [followingData, followersData] = await Promise.all([
          getFollowing(profileId),
          getFollowers(profileId),
        ]);

        setFollowing(followingData.items || []);
        setFollowers(followersData.items || []);
      } catch (err: any) {
        console.error('Failed to load friends:', err);
        let errorMessage = 'Failed to load your friends';
        
        // Handle different types of errors
        if (err.message) {
          errorMessage = err.message;
        } else if (err.name === 'TypeError') {
          if (err.message?.includes('Failed to fetch')) {
            errorMessage = 'Network error. Please check your connection and ensure the backend server is running at http://localhost:8000';
          } else {
            errorMessage = 'Network error. Please try refreshing the page.';
          }
        } else if (err.status === 404) {
          errorMessage = 'Profile not found. Please log in again.';
        } else if (err.status === 401 || err.status === 403) {
          errorMessage = 'Authentication error. Please log in again.';
        }
        
        setError(errorMessage);
      } finally {
        setIsLoading(false);
      }
    };

    loadFriends();
    // Preload follow requests so counts are accurate
    loadFollowRequests();
  }, [profileId, loadFollowRequests]);

  // Refresh requests whenever the Requests tab becomes active
  useEffect(() => {
    if (activeTab === 'requests') {
      loadFollowRequests();
    }
  }, [activeTab, loadFollowRequests]);

  // Debounced search function
  const performSearch = useCallback(async (query: string) => {
    if (!query || query.trim().length < 1) {
      setSearchResults([]);
      setSearchError(null);
      return;
    }

    if (!profileId) {
      setSearchError('Please log in to search for users');
      return;
    }

    setIsSearching(true);
    setSearchError(null);

    try {
      const results = await searchUsers(query, profileId);
      setSearchResults(results.items);
    } catch (err: any) {
      console.error('Failed to search users:', err);
      setSearchError(err.message || 'Failed to search users');
      setSearchResults([]);
    } finally {
      setIsSearching(false);
    }
  }, [profileId]);

  // Debounce search input
  useEffect(() => {
    // Don't search if query is empty or tab is not active
    if (!searchQuery.trim() || activeTab !== 'search') {
      if (activeTab !== 'search') {
        // Clear results when switching away from search tab
        setSearchResults([]);
        setSearchError(null);
      }
      return;
    }

    const timeoutId = setTimeout(() => {
      if (activeTab === 'search' && searchQuery.trim().length >= 1) {
        performSearch(searchQuery);
      }
    }, 300); // 300ms debounce

    return () => clearTimeout(timeoutId);
  }, [searchQuery, activeTab, performSearch]);

  const handleSearchChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setSearchQuery(e.target.value);
  };

  const clearSearch = () => {
    setSearchQuery('');
    setSearchResults([]);
    setSearchError(null);
  };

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

      <Tabs value={activeTab} onValueChange={(v) => setActiveTab(v as 'following' | 'followers' | 'search' | 'requests')} className="w-full">
        <TabsList className="grid w-full grid-cols-4 bg-black rounded-lg p-1">
          <TabsTrigger
            value="following"
            className="text-white data-[state=active]:bg-white data-[state=active]:text-black"
          >
            Following{following.length > 0 ? ` (${following.length})` : ''}
          </TabsTrigger>
          <TabsTrigger
            value="followers"
            className="text-white data-[state=active]:bg-white data-[state=active]:text-black"
          >
            Followers{followers.length > 0 ? ` (${followers.length})` : ''}
          </TabsTrigger>
          <TabsTrigger
            value="requests"
            className="text-white data-[state=active]:bg-white data-[state=active]:text-black"
          >
            Requests{receivedRequests.length > 0 ? ` (${receivedRequests.length})` : ''}
          </TabsTrigger>
          <TabsTrigger
            value="search"
            className="flex items-center justify-center text-white data-[state=active]:bg-white data-[state=active]:text-black"
          >
            <Search className="h-4 w-4 mr-2" />
            Search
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
                  <Link href={`/user/${user.id}`} className="flex items-center gap-3 flex-1 hover:opacity-80 transition-opacity">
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
                  </Link>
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
                  <Link href={`/user/${user.id}`} className="flex items-center gap-3 flex-1 hover:opacity-80 transition-opacity">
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
                  </Link>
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

        <TabsContent value="requests" className="mt-6">
          {isLoadingRequests ? (
            <div className="flex items-center justify-center py-12">
              <Loader2 className="h-6 w-6 animate-spin text-[var(--brand)]" />
            </div>
          ) : (
            <div className="space-y-6">
              {/* Received Requests */}
              <div>
                <h3 className="text-lg font-semibold mb-4">Received Requests</h3>
                {receivedRequests.length === 0 ? (
                  <div className="text-center py-8 border rounded-lg">
                    <UserPlus className="h-8 w-8 text-muted-foreground mx-auto mb-2" />
                    <p className="text-muted-foreground">No pending follow requests</p>
                  </div>
                ) : (
                  <div className="grid gap-4">
                    {receivedRequests.map((request) => (
                      <div
                        key={request.request_id}
                        className="flex items-center justify-between p-4 border rounded-lg hover:bg-accent/50 transition-colors"
                      >
                        <div className="flex items-center gap-3">
                          <Avatar className="h-10 w-10">
                            <AvatarFallback className="bg-[var(--brand)] text-white">
                              {request.profile.username.charAt(0).toUpperCase()}
                            </AvatarFallback>
                          </Avatar>
                          <div>
                            <p className="font-medium">{request.profile.username}</p>
                            {request.profile.first_name && request.profile.last_name && (
                              <p className="text-sm text-muted-foreground">
                                {request.profile.first_name} {request.profile.last_name}
                              </p>
                            )}
                          </div>
                        </div>
                        {profileId && (
                          <div className="flex gap-2">
                            <Button
                              size="sm"
                              onClick={async () => {
                                try {
                                  await approveFollowRequest(profileId, request.request_id);
                                  // Refresh requests and following lists
                                  const [received, sent, followingData, followersData] = await Promise.all([
                                    getFollowRequests(profileId, 'received'),
                                    getFollowRequests(profileId, 'sent'),
                                    getFollowing(profileId),
                                    getFollowers(profileId),
                                  ]);
                                  setReceivedRequests(received.items || []);
                                  setSentRequests(sent.items || []);
                                  setFollowing(followingData.items || []);
                                  setFollowers(followersData.items || []);
                                } catch (err) {
                                  console.error('Failed to approve request:', err);
                                }
                              }}
                            >
                              Approve
                            </Button>
                            <Button
                              size="sm"
                              variant="outline"
                              onClick={async () => {
                                try {
                                  await rejectFollowRequest(profileId, request.request_id);
                                  // Refresh requests
                                  const [received, sent] = await Promise.all([
                                    getFollowRequests(profileId, 'received'),
                                    getFollowRequests(profileId, 'sent'),
                                  ]);
                                  setReceivedRequests(received.items || []);
                                  setSentRequests(sent.items || []);
                                } catch (err) {
                                  console.error('Failed to reject request:', err);
                                }
                              }}
                            >
                              Reject
                            </Button>
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Sent Requests */}
              <div>
                <h3 className="text-lg font-semibold mb-4">Sent Requests</h3>
                {sentRequests.length === 0 ? (
                  <div className="text-center py-8 border rounded-lg">
                    <UserPlus className="h-8 w-8 text-muted-foreground mx-auto mb-2" />
                    <p className="text-muted-foreground">No pending sent requests</p>
                  </div>
                ) : (
                  <div className="grid gap-4">
                    {sentRequests.map((request) => (
                      <div
                        key={request.request_id}
                        className="flex items-center justify-between p-4 border rounded-lg hover:bg-accent/50 transition-colors"
                      >
                        <div className="flex items-center gap-3">
                          <Avatar className="h-10 w-10">
                            <AvatarFallback className="bg-[var(--brand)] text-white">
                              {request.profile.username.charAt(0).toUpperCase()}
                            </AvatarFallback>
                          </Avatar>
                          <div>
                            <p className="font-medium">{request.profile.username}</p>
                            {request.profile.first_name && request.profile.last_name && (
                              <p className="text-sm text-muted-foreground">
                                {request.profile.first_name} {request.profile.last_name}
                              </p>
                            )}
                          </div>
                        </div>
                        <span className="text-sm text-muted-foreground">Pending...</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          )}
        </TabsContent>

        <TabsContent value="search" className="mt-6">
          <div className="space-y-4">
            {/* Search Input */}
            <div className="relative">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-muted-foreground h-4 w-4" />
              <Input
                type="text"
                placeholder="Search by username or email..."
                value={searchQuery}
                onChange={handleSearchChange}
                className="pl-10 pr-10"
              />
              {searchQuery && (
                <Button
                  variant="ghost"
                  size="icon"
                  className="absolute right-1 top-1/2 transform -translate-y-1/2 h-8 w-8"
                  onClick={clearSearch}
                >
                  <X className="h-4 w-4" />
                </Button>
              )}
            </div>

            {/* Search Error */}
            {searchError && (
              <div className="text-sm text-red-500">{searchError}</div>
            )}

            {/* Search Loading */}
            {isSearching && (
              <div className="flex items-center justify-center py-8">
                <Loader2 className="h-6 w-6 animate-spin text-[var(--brand)]" />
              </div>
            )}

            {/* Search Results */}
            {!isSearching && searchQuery.trim().length >= 1 && (
              <>
                {searchResults.length === 0 ? (
                  <div className="text-center py-12">
                    <Search className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
                    <h3 className="text-lg font-semibold mb-2">No users found</h3>
                    <p className="text-muted-foreground">
                      Try searching with a different username or email
                    </p>
                  </div>
                ) : (
                  <div className="grid gap-4">
                    {searchResults.map((user) => (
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
                            {user.bio && (
                              <p className="text-sm text-muted-foreground mt-1">{user.bio}</p>
                            )}
                          </div>
                        </div>
                        {profileId && (
                          <FollowButton
                            targetProfileId={user.id}
                            onFollowChange={() => {
                              // Refresh following list after follow/unfollow
                              if (profileId) {
                                getFollowing(profileId).then(data => setFollowing(data.items));
                              }
                            }}
                          />
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </>
            )}

            {/* Empty State (no search query) */}
            {!isSearching && searchQuery.trim().length === 0 && (
              <div className="text-center py-12">
                <Search className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
                <h3 className="text-lg font-semibold mb-2">Search for users</h3>
                <p className="text-muted-foreground">
                  Enter a username or email to find and follow users
                </p>
              </div>
            )}
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
}

