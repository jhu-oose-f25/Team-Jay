"use client";

import { useState, useEffect } from "react";
import { Button } from "@/components/ui/button";
import { followUser, unfollowUser, getFollowStatus, FollowStatus } from "@/lib/api";
import { useProfile } from "@/contexts/profile-context";
import { UserPlus, UserMinus, UserCheck } from "lucide-react";

interface FollowButtonProps {
  targetProfileId: string;
  onFollowChange?: (isFollowing: boolean) => void;
  variant?: "default" | "outline" | "ghost";
  size?: "default" | "sm" | "lg" | "icon";
}

export function FollowButton({
  targetProfileId,
  onFollowChange,
  variant = "default",
  size = "default",
}: FollowButtonProps) {
  const { profileId } = useProfile();
  const [isFollowing, setIsFollowing] = useState(false);
  const [isMutual, setIsMutual] = useState(false);
  const [hasPendingRequest, setHasPendingRequest] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [isActionLoading, setIsActionLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Don't show button if user is trying to follow themselves
  if (!profileId || profileId === targetProfileId) {
    return null;
  }

  useEffect(() => {
    if (!profileId) return;

    const loadFollowStatus = async () => {
      try {
        setIsLoading(true);
        const status: FollowStatus = await getFollowStatus(
          profileId,
          targetProfileId
        );
        setIsFollowing(status.is_following);
        setIsMutual(status.is_mutual);
        setHasPendingRequest(status.has_pending_request || false);
      } catch (err) {
        console.error("Error loading follow status:", err);
        setError("Failed to load follow status");
      } finally {
        setIsLoading(false);
      }
    };

    loadFollowStatus();
  }, [profileId, targetProfileId]);

  const handleToggleFollow = async () => {
    if (!profileId || isActionLoading) return;

    try {
      setIsActionLoading(true);
      setError(null);

      if (isFollowing) {
        await unfollowUser(profileId, targetProfileId);
        setIsFollowing(false);
        setIsMutual(false);
        setHasPendingRequest(false);
        onFollowChange?.(false);
      } else {
        await followUser(profileId, targetProfileId);
        // After sending request, check status
        const status: FollowStatus = await getFollowStatus(
          profileId,
          targetProfileId
        );
        setIsFollowing(status.is_following);
        setIsMutual(status.is_mutual);
        setHasPendingRequest(status.has_pending_request || false);
        onFollowChange?.(status.is_following);
      }
    } catch (err) {
      console.error("Error toggling follow:", err);
      setError(err instanceof Error ? err.message : "Failed to update follow status");
    } finally {
      setIsActionLoading(false);
    }
  };

  if (isLoading) {
    return (
      <Button variant={variant} size={size} disabled>
        Loading...
      </Button>
    );
  }

  if (error && !isFollowing) {
    return (
      <Button
        variant={variant}
        size={size}
        onClick={handleToggleFollow}
        disabled={isActionLoading}
      >
        <UserPlus className="mr-2 h-4 w-4" />
        Follow
      </Button>
    );
  }

  return (
    <Button
      variant={isFollowing ? "outline" : variant}
      size={size}
      onClick={handleToggleFollow}
      disabled={isActionLoading || hasPendingRequest}
    >
      {isFollowing ? (
        <>
          {isMutual ? (
            <UserCheck className="mr-2 h-4 w-4" />
          ) : (
            <UserMinus className="mr-2 h-4 w-4" />
          )}
          {isMutual ? "Friends" : "Following"}
        </>
      ) : hasPendingRequest ? (
        <>
          <UserPlus className="mr-2 h-4 w-4" />
          Request Sent
        </>
      ) : (
        <>
          <UserPlus className="mr-2 h-4 w-4" />
          Follow
        </>
      )}
    </Button>
  );
}

