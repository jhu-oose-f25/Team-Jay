"use client";

import { useState, useEffect } from "react";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { getFollowing, getFollowers, ProfileSummary } from "@/lib/api";
import { useProfile } from "@/contexts/profile-context";
import { FollowButton } from "./follow-button";
import { UserPlus, Users } from "lucide-react";

interface FollowListProps {
  profileId: string;
  type: "following" | "followers";
  title?: string;
}

export function FollowList({ profileId, type, title }: FollowListProps) {
  const { profileId: currentUserId } = useProfile();
  const [profiles, setProfiles] = useState<ProfileSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [page, setPage] = useState(0);
  const limit = 20;

  const displayTitle = title || (type === "following" ? "Following" : "Followers");

  useEffect(() => {
    const loadList = async () => {
      try {
        setIsLoading(true);
        setError(null);

        const response =
          type === "following"
            ? await getFollowing(profileId, limit, page * limit)
            : await getFollowers(profileId, limit, page * limit);

        setProfiles(response.items);
        setTotal(response.total);
      } catch (err) {
        console.error(`Error loading ${type}:`, err);
        setError(err instanceof Error ? err.message : `Failed to load ${type}`);
      } finally {
        setIsLoading(false);
      }
    };

    if (profileId) {
      loadList();
    }
  }, [profileId, type, page]);

  const getInitials = (profile: ProfileSummary) => {
    if (profile.first_name && profile.last_name) {
      return `${profile.first_name[0]}${profile.last_name[0]}`.toUpperCase();
    }
    if (profile.username) {
      return profile.username.substring(0, 2).toUpperCase();
    }
    return "U";
  };

  const getDisplayName = (profile: ProfileSummary) => {
    if (profile.first_name && profile.last_name) {
      return `${profile.first_name} ${profile.last_name}`;
    }
    return profile.username;
  };

  if (isLoading && page === 0) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>{displayTitle}</CardTitle>
          <CardDescription>Loading...</CardDescription>
        </CardHeader>
      </Card>
    );
  }

  if (error && page === 0) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>{displayTitle}</CardTitle>
          <CardDescription className="text-destructive">{error}</CardDescription>
        </CardHeader>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Users className="h-5 w-5" />
          {displayTitle} ({total})
        </CardTitle>
        <CardDescription>
          {type === "following"
            ? "People you are following"
            : "People following you"}
        </CardDescription>
      </CardHeader>
      <CardContent>
        {profiles.length === 0 ? (
          <div className="text-center py-8 text-muted-foreground">
            <UserPlus className="h-12 w-12 mx-auto mb-4 opacity-50" />
            <p>No {type} yet</p>
          </div>
        ) : (
          <div className="space-y-4">
            {profiles.map((profile) => (
              <div
                key={profile.id}
                className="flex items-center justify-between p-3 rounded-lg border hover:bg-accent transition-colors"
              >
                <div className="flex items-center gap-3 flex-1">
                  <Avatar>
                    <AvatarImage src={profile.avatar_url} alt={getDisplayName(profile)} />
                    <AvatarFallback>{getInitials(profile)}</AvatarFallback>
                  </Avatar>
                  <div className="flex-1 min-w-0">
                    <p className="font-medium truncate">{getDisplayName(profile)}</p>
                    <p className="text-sm text-muted-foreground truncate">
                      @{profile.username}
                    </p>
                    {profile.bio && (
                      <p className="text-sm text-muted-foreground truncate mt-1">
                        {profile.bio}
                      </p>
                    )}
                  </div>
                </div>
                {currentUserId && currentUserId !== profile.id && (
                  <FollowButton
                    targetProfileId={profile.id}
                    variant="outline"
                    size="sm"
                  />
                )}
              </div>
            ))}

            {total > (page + 1) * limit && (
              <div className="flex justify-center pt-4">
                <Button
                  variant="outline"
                  onClick={() => setPage(page + 1)}
                  disabled={isLoading}
                >
                  Load More
                </Button>
              </div>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  );
}

