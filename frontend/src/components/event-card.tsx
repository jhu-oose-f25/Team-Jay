"use client";

import { useState, useEffect } from "react";
import Image from "next/image";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import {
  Bookmark,
  Info,
  MapPin,
  Clock,
  Navigation,
  Loader2,
  Calendar,
  CalendarCheck,
  CalendarPlus,
  DownloadCloud,
  Bell,
  BellOff,
  Users,
} from "lucide-react";
import { ReminderDialog } from "./reminder-dialog";
import { EventItem } from "@/types/event";
import { FeedbackWidget } from "./feedback-widget";
import { useProfile } from "@/contexts/profile-context";
import {
  addBookmark,
  removeBookmark,
  checkBookmarkStatus,
  setAttendance,
  removeAttendance,
  getUserActivity,
  addReminder,
  removeReminder,
  checkReminderStatus,
} from "@/lib/api";
import { downloadICSFile, getGoogleCalendarUrl } from "@/lib/calendar";
import dynamic from "next/dynamic";

// Dynamically import EventsMap to avoid SSR issues
const EventsMap = dynamic(
  () => import("./events-map").then((mod) => ({ default: mod.EventsMap })),
  {
    ssr: false,
    loading: () => (
      <div className="h-[300px] bg-gray-100 animate-pulse rounded-lg" />
    ),
  }
);

interface EventCardProps {
  event: EventItem;
  onFeedbackSubmitted?: () => void;
  onBookmarkChange?: (eventId: string, isBookmarked: boolean) => void;
  initialBookmarkStatus?: boolean;
  existingFeedbackRating?: number;
}

// Import shared constants to avoid duplication (DRY principle)
import { CATEGORY_EMOJIS, CATEGORY_GRADIENTS, CATEGORY_COLORS } from "@/lib/constants";

// Use imported constants
const categoryEmojis = CATEGORY_EMOJIS;
const categoryGradients = CATEGORY_GRADIENTS;

// Get Unsplash image URL for category (free, no API key needed for basic usage)
function getCategoryImageUrl(category: string): string | null {
  const categoryMap: Record<string, string> = {
    Music: "https://images.unsplash.com/photo-1493225457124-a3eb161ffa5f?w=800&h=600&fit=crop&q=80",
    "Arts & Theatre": "https://images.unsplash.com/photo-1492684223066-81342ee5ff30?w=800&h=600&fit=crop&q=80",
    Arts: "https://images.unsplash.com/photo-1492684223066-81342ee5ff30?w=800&h=600&fit=crop&q=80",
    Academic: "https://images.unsplash.com/photo-1523050854058-8df90110c9f1?w=800&h=600&fit=crop&q=80",
    Sports: "https://images.unsplash.com/photo-1579952363873-27f3bade9f55?w=800&h=600&fit=crop&q=80",
    Volunteering: "https://images.unsplash.com/photo-1559027615-cd4628902d4a?w=800&h=600&fit=crop&q=80",
    Tech: "https://images.unsplash.com/photo-1518770660439-4636190af475?w=800&h=600&fit=crop&q=80",
    Social: "https://images.unsplash.com/photo-1511578314322-379afb476865?w=800&h=600&fit=crop&q=80",
    Outdoors: "https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800&h=600&fit=crop&q=80",
    Film: "https://images.unsplash.com/photo-1489599849927-2ee91cede3ba?w=800&h=600&fit=crop&q=80",
    Food: "https://images.unsplash.com/photo-1555939594-58d7cb561ad1?w=800&h=600&fit=crop&q=80",
  };
  
  return categoryMap[category] || categoryMap["Social"];
}

// Use imported category colors
const categoryColors = CATEGORY_COLORS;

// Hash function to generate consistent colors based on event ID or venue name
function hashToColor(seed: string): string {
  let hash = 0;
  for (let i = 0; i < seed.length; i++) {
    hash = (hash * 31 + seed.charCodeAt(i)) | 0;
  }
  const hue = Math.abs(hash) % 360;
  return `hsl(${hue}, 70%, 92%)`;
}

// Get category emoji
function getCategoryEmoji(categories: string[]): string {
  if (!categories || categories.length === 0) return "📍";
  const category = categories[0];
  return categoryEmojis[category] || categoryEmojis.Other;
}

// Get category gradient
function getCategoryGradient(categories: string[]): string {
  if (!categories || categories.length === 0) return categoryGradients.Other;
  const category = categories[0];
  return categoryGradients[category] || categoryGradients.Other;
}

function formatFriendStatus(status?: string) {
  switch (status) {
    case "attending":
      return "going";
    case "interested":
      return "interested";
    case "attended":
      return "attended";
    case "bookmarked":
      return "saved";
    default:
      return "active";
  }
}

const FRIEND_BADGE_LIMIT = 3;

// EventImage component with improved placeholder and category stock images
function EventImage({ event }: { event: EventItem }) {
  const icon = getCategoryEmoji(event.categories);
  const gradient = getCategoryGradient(event.categories);
  const categoryImageUrl = event.categories?.[0] ? getCategoryImageUrl(event.categories[0]) : null;
  const [imageError, setImageError] = useState(false);
  const [categoryImageError, setCategoryImageError] = useState(false);

  // Priority: 1. Event thumbnail, 2. Category stock image, 3. Beautiful placeholder
  if (event.thumbnailUrl && !imageError) {
    return (
      <Image
        src={event.thumbnailUrl}
        alt={`${event.title} event`}
        fill
        className="object-cover group-hover:scale-105 transition-transform duration-300"
        onError={() => {
          setImageError(true);
        }}
      />
    );
  }

  // Try category stock image if event image failed or doesn't exist
  if (categoryImageUrl && !categoryImageError) {
    return (
      <div className="relative w-full h-full">
        <Image
          src={categoryImageUrl}
          alt={`${event.categories[0]} event`}
          fill
          className="object-cover group-hover:scale-105 transition-transform duration-300 opacity-90"
          onError={() => {
            setCategoryImageError(true);
          }}
        />
        {/* Overlay to make text readable and add depth */}
        <div className="absolute inset-0 bg-gradient-to-t from-black/30 via-transparent to-black/10" />
      </div>
    );
  }

  // Beautiful placeholder design - modern and intentional
  return (
    <div
      className={`w-full h-full bg-gradient-to-br ${gradient} flex flex-col items-center justify-center relative overflow-hidden group-hover:scale-105 transition-transform duration-300`}
      role="img"
      aria-label={`${event.categories[0] || 'Event'} event category`}
    >
      {/* Decorative circles */}
      <div className="absolute top-0 right-0 w-32 h-32 bg-white/10 rounded-full -mr-16 -mt-16 blur-2xl" />
      <div className="absolute bottom-0 left-0 w-24 h-24 bg-white/10 rounded-full -ml-12 -mb-12 blur-xl" />
      
      {/* Main icon */}
      <div className="relative z-10 flex flex-col items-center">
        <span className="text-7xl md:text-8xl mb-2 drop-shadow-lg filter">{icon}</span>
        {event.categories?.[0] && (
          <span className="text-xs font-semibold text-gray-600 uppercase tracking-wider px-3 py-1 bg-white/60 backdrop-blur-sm rounded-full">
            {event.categories[0]}
          </span>
        )}
      </div>
      
      {/* Subtle geometric pattern */}
      <div 
        className="absolute inset-0 opacity-[0.03]" 
        style={{
          backgroundImage: `
            linear-gradient(45deg, transparent 40%, rgba(0,0,0,0.1) 50%, transparent 60%),
            linear-gradient(-45deg, transparent 40%, rgba(0,0,0,0.1) 50%, transparent 60%)
          `,
          backgroundSize: '40px 40px',
        }} 
      />
    </div>
  );
}

export function EventCard({
  event,
  onFeedbackSubmitted,
  onBookmarkChange,
  initialBookmarkStatus,
  existingFeedbackRating,
}: EventCardProps) {
  const [isBookmarked, setIsBookmarked] = useState(
    initialBookmarkStatus ?? false
  );
  const [isBookmarkLoading, setIsBookmarkLoading] = useState(false);
  const [attendanceStatus, setAttendanceStatus] = useState<'interested' | 'attending' | 'attended' | null>(null);
  const [isAttendanceLoading, setIsAttendanceLoading] = useState(false);
  const [hasReminder, setHasReminder] = useState(false);
  const [isReminderLoading, setIsReminderLoading] = useState(false);
  const [reminderMinutes, setReminderMinutes] = useState<number | null>(null);
  const [isReminderDialogOpen, setIsReminderDialogOpen] = useState(false);
  const [showMapDialog, setShowMapDialog] = useState(false);
  const { profileId } = useProfile();
  const friendActivities = event.friendActivities || [];
  const visibleFriendBadges = friendActivities.slice(0, FRIEND_BADGE_LIMIT);
  const hiddenFriends = Math.max(
    0,
    friendActivities.length - FRIEND_BADGE_LIMIT
  );
  const hasFriendHighlights =
    !!event.friendRecommendationReason || friendActivities.length > 0;

  // Check if event has location data
  const hasLocation = event.venue?.latitude && event.venue?.longitude;

  // Helper function to check if a string is a valid UUID format
  const isValidUUID = (str: string): boolean => {
    const uuidRegex =
      /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
    return uuidRegex.test(str);
  };

  // Load bookmark status on mount (only for real events with UUIDs, not mock data)
  // Skip if initialBookmarkStatus was provided
  useEffect(() => {
    if (initialBookmarkStatus !== undefined) {
      // Status already provided, no need to fetch
      return;
    }

    if (profileId && event.id && isValidUUID(event.id)) {
      const loadBookmarkStatus = async () => {
        try {
          const bookmarked = await checkBookmarkStatus(profileId, event.id);
          setIsBookmarked(bookmarked);
        } catch (error) {
          console.error("Failed to load bookmark status:", error);
        }
      };
      loadBookmarkStatus();
    }
  }, [profileId, event.id, initialBookmarkStatus]);

  // Load attendance status on mount
  useEffect(() => {
    if (profileId && event.id) {
      const loadAttendanceStatus = async () => {
        try {
          const activity = await getUserActivity(profileId);
          
          // Check if event is in any of the attendance lists
          const isInterested = activity.interested.some((e: any) => e.id === event.id);
          const isAttending = activity.attending.some((e: any) => e.id === event.id);
          const hasAttended = activity.attended.some((e: any) => e.id === event.id);
          
          if (hasAttended) setAttendanceStatus('attended');
          else if (isAttending) setAttendanceStatus('attending');
          else if (isInterested) setAttendanceStatus('interested');
          else setAttendanceStatus(null);
        } catch (error) {
          console.error('Failed to load attendance status:', error);
        }
      };
      loadAttendanceStatus();
    }
  }, [profileId, event.id]);

  // Load reminder status on mount
  useEffect(() => {
    if (profileId && event.id && isValidUUID(event.id)) {
      const loadReminderStatus = async () => {
        try {
          const reminder = await checkReminderStatus(profileId, event.id);
          setHasReminder(reminder !== null);
          setReminderMinutes(reminder?.reminder_minutes || null);
        } catch (error) {
          console.error('Failed to load reminder status:', error);
        }
      };
      loadReminderStatus();
    }
  }, [profileId, event.id]);

  const handleBookmarkToggle = async () => {
    if (!profileId) {
      // If not logged in, could redirect to login or show a message
      return;
    }

    // Only allow bookmarking for real events with UUIDs (not mock data)
    if (!isValidUUID(event.id)) {
      console.warn("Cannot bookmark mock data events");
      return;
    }

    setIsBookmarkLoading(true);
    try {
      if (isBookmarked) {
        await removeBookmark(profileId, event.id);
        setIsBookmarked(false);
        onBookmarkChange?.(event.id, false);
      } else {
        await addBookmark(profileId, event.id);
        setIsBookmarked(true);
        onBookmarkChange?.(event.id, true);
      }
    } catch (error) {
      console.error("Failed to toggle bookmark:", error);
      // Optionally show an error message to the user
    } finally {
      setIsBookmarkLoading(false);
    }
  };

  const handleRSVP = async (status: 'interested' | 'attending' | 'attended') => {
    if (!profileId) return;
    
    setIsAttendanceLoading(true);
    try {
      // If clicking the same status, remove it (toggle off)
      if (attendanceStatus === status) {
        await removeAttendance(profileId, event.id);
        setAttendanceStatus(null);
      } else {
        await setAttendance(profileId, event.id, status);
        setAttendanceStatus(status);
        
        // If RSVP'ing as attending, also bookmark the event (add to My Collections)
        if (status === 'attending' && !isBookmarked) {
          try {
            await addBookmark(profileId, event.id);
            setIsBookmarked(true);
            onBookmarkChange?.(event.id, true);
          } catch (bookmarkError) {
            console.error('Failed to auto-bookmark event:', bookmarkError);
            // Don't fail the whole RSVP if bookmark fails
          }
        }
      }
    } catch (error) {
      console.error('Failed to update RSVP:', error);
    } finally {
      setIsAttendanceLoading(false);
    }
  };

  const handleReminderClick = () => {
    if (!profileId) {
      console.warn("Cannot set reminder: no profile ID");
      return;
    }

    // Ensure event ID is a string
    const eventIdStr = String(event.id || '');

    // Only allow reminders for real events with UUIDs (not mock data)
    if (!isValidUUID(eventIdStr)) {
      console.warn("Cannot set reminder for mock data events. Event ID:", eventIdStr, "Type:", typeof event.id);
      return;
    }

    // If reminder exists, allow removing it directly
      if (hasReminder) {
      handleRemoveReminder();
      } else {
      // Open dialog to set reminder
      setIsReminderDialogOpen(true);
    }
  };

  const handleSetReminder = async (minutes: number) => {
    if (!profileId) return;

    const eventIdStr = String(event.id || '');
    setIsReminderLoading(true);
    try {
      await addReminder(profileId, eventIdStr, minutes);
        setHasReminder(true);
      setReminderMinutes(minutes);
    } catch (error) {
      console.error("Failed to set reminder:", error);
      alert("Failed to set reminder. Please try again.");
      throw error;
    } finally {
      setIsReminderLoading(false);
    }
  };

  const handleRemoveReminder = async () => {
    if (!profileId) return;

    const eventIdStr = String(event.id || '');
    setIsReminderLoading(true);
    try {
      await removeReminder(profileId, eventIdStr);
      setHasReminder(false);
      setReminderMinutes(null);
    } catch (error) {
      console.error("Failed to remove reminder:", error);
      alert("Failed to remove reminder. Please try again.");
    } finally {
      setIsReminderLoading(false);
    }
  };

  const formatReminderTime = (minutes: number | null): string => {
    if (!minutes) return '';
    if (minutes < 60) {
      return `${minutes} minute${minutes !== 1 ? 's' : ''}`;
    } else if (minutes < 1440) {
      const hours = minutes / 60;
      return `${hours} hour${hours !== 1 ? 's' : ''}`;
    } else {
      const days = minutes / 1440;
      return `${days} day${days !== 1 ? 's' : ''}`;
    }
  };

  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    const now = new Date();

    // Format time
    const time = date.toLocaleTimeString("en-US", {
      hour: "numeric",
      minute: "2-digit",
      hour12: true,
      timeZone: "America/New_York", // Baltimore timezone
    });

    // Get start of current week (Monday)
    const startOfWeek = new Date(now);
    const dayOfWeek = now.getDay();
    const daysToMonday = dayOfWeek === 0 ? -6 : 1 - dayOfWeek; // Sunday = 0, so go back 6 days
    startOfWeek.setDate(now.getDate() + daysToMonday);
    startOfWeek.setHours(0, 0, 0, 0);

    // Get end of current week (Sunday)
    const endOfWeek = new Date(startOfWeek);
    endOfWeek.setDate(startOfWeek.getDate() + 6);
    endOfWeek.setHours(23, 59, 59, 999);

    // If event is within current week (Monday to Sunday), show day of week
    if (date >= startOfWeek && date <= endOfWeek) {
      const dayOfWeek = date.toLocaleDateString("en-US", {
        weekday: "long",
        timeZone: "America/New_York",
      });
      return `${dayOfWeek} • ${time}`;
    } else {
      // For events outside current week, show full date
      const fullDate = date.toLocaleDateString("en-US", {
        month: "numeric",
        day: "numeric",
        year: "numeric",
        timeZone: "America/New_York",
      });
      return `${fullDate} • ${time}`;
    }
  };

  const formatDistance = (miles?: number) => {
    if (!miles) return "";
    return `${miles.toFixed(1)} mi`;
  };

  const getCategoryColor = (category: string) => {
    return categoryColors[category] || categoryColors.Other;
  };

  return (
    <TooltipProvider>
      <article
        className="group hover-lift shadow-soft rounded-card overflow-hidden bg-white border border-border/50"
        aria-labelledby={`event-title-${event.id}`}
      >
        {/* Image Area */}
        <div className="relative aspect-video overflow-hidden">
          <EventImage event={event} />

          {/* Date Badge */}
          <Badge
            className="absolute top-3 left-3 bg-white/90 text-[var(--fg)] border-0 shadow-sm"
            variant="secondary"
          >
            <Clock className="w-3 h-3 mr-1" />
            {formatDate(event.startAt)}
          </Badge>
        </div>

        <CardContent className="p-5">
          {/* Title */}
          <h3
            id={`event-title-${event.id}`}
            className="font-display font-bold text-xl text-[var(--fg)] line-clamp-2 mb-3"
          >
            {event.title}
          </h3>

          {/* Meta Row */}
          <div className="flex items-center text-sm text-muted-foreground mb-3">
            <span className="font-medium">{event.venue?.name}</span>
            {(event.venue?.addressShort || event.venue?.city) && (
              <>
                <span className="mx-2">·</span>
                <span className="flex items-center">
                  <MapPin className="w-3 h-3 mr-1" />
                  {event.venue?.addressShort || event.venue?.city}
                </span>
              </>
            )}
            {event.distanceMiles && hasLocation && (
              <>
                <span className="mx-2">·</span>
                <Dialog open={showMapDialog} onOpenChange={setShowMapDialog}>
                  <DialogTrigger asChild>
                    <button
                      className="flex items-center gap-1 hover:text-[var(--brand)] hover:underline cursor-pointer transition-colors"
                      aria-label="View location on map"
                    >
                      <Navigation className="w-3 h-3" />
                      <span>{formatDistance(event.distanceMiles)}</span>
                    </button>
                  </DialogTrigger>
                  <DialogContent className="max-w-3xl max-h-[90vh]">
                    <DialogHeader>
                      <DialogTitle>{event.title}</DialogTitle>
                    </DialogHeader>
                    <div className="space-y-4">
                      {/* Address Information */}
                      <div className="bg-gray-50 p-4 rounded-lg">
                        <h4 className="font-semibold text-sm text-gray-700 mb-2">
                          Location
                        </h4>
                        <div className="space-y-1 text-sm">
                          {event.venue?.name && (
                            <p className="font-medium">{event.venue.name}</p>
                          )}
                          {event.venue?.address && (
                            <p className="text-gray-600">
                              {event.venue.address}
                            </p>
                          )}
                          {(event.venue?.city ||
                            event.venue?.state ||
                            event.venue?.zipCode) && (
                            <p className="text-gray-600">
                              {[
                                event.venue?.city,
                                event.venue?.state,
                                event.venue?.zipCode,
                              ]
                                .filter(Boolean)
                                .join(", ")}
                            </p>
                          )}
                          {event.distanceMiles && (
                            <p className="text-[var(--brand)] font-medium mt-2">
                              <Navigation className="w-3 h-3 inline mr-1" />
                              {formatDistance(event.distanceMiles)} away
                            </p>
                          )}
                        </div>
                      </div>

                      {/* Map */}
                      <div className="h-[400px] rounded-lg overflow-hidden border">
                        <EventsMap
                          items={[
                            {
                              id: event.id,
                              lat: event.venue!.latitude!,
                              lon: event.venue!.longitude!,
                              title: event.title,
                              venue_name: event.venue?.name,
                              start_time: event.startAt,
                            },
                          ]}
                          center={[
                            event.venue!.latitude!,
                            event.venue!.longitude!,
                          ]}
                          zoom={15}
                          height={400}
                        />
                      </div>

                      {/* Action Buttons */}
                      <div className="flex gap-2">
                        <Button
                          className="flex-1"
                          onClick={() => {
                            const googleMapsUrl = `https://www.google.com/maps/dir/?api=1&destination=${
                              event.venue!.latitude
                            },${event.venue!.longitude}`;
                            window.open(googleMapsUrl, "_blank");
                          }}
                        >
                          <Navigation className="w-4 h-4 mr-2" />
                          Get Directions
                        </Button>
                        <Button
                          variant="outline"
                          onClick={() => {
                            const googleMapsUrl = `https://www.google.com/maps/search/?api=1&query=${
                              event.venue!.latitude
                            },${event.venue!.longitude}`;
                            window.open(googleMapsUrl, "_blank");
                          }}
                        >
                          <MapPin className="w-4 h-4 mr-2" />
                          View in Google Maps
                        </Button>
                      </div>
                    </div>
                  </DialogContent>
                </Dialog>
              </>
            )}
            {event.distanceMiles && !hasLocation && (
              <>
                <span className="mx-2">·</span>
                <Tooltip>
                  <TooltipTrigger asChild>
                    <span className="flex items-center gap-1 text-gray-400">
                      <Navigation className="w-3 h-3" />
                      <span>{formatDistance(event.distanceMiles)}</span>
                    </span>
                  </TooltipTrigger>
                  <TooltipContent>
                    <p>Location details not available</p>
                  </TooltipContent>
                </Tooltip>
              </>
            )}
          </div>

          {/* Organizer Info - only show if organizer exists */}
          {event.organizer && (
            <div className="flex items-center justify-between text-xs text-muted-foreground mb-3">
              <div className="flex items-center">
                <span>by {event.organizer.name}</span>
                {event.organizer.verified && (
                  <Badge
                    variant="outline"
                    className="ml-2 text-xs bg-green-50 text-green-700 border-green-200"
                  >
                    ✓ Verified
                  </Badge>
                )}
              </div>
              {event.provider && (
                <Badge
                  variant="outline"
                  className="text-xs bg-blue-50 text-blue-700 border-blue-200"
                >
                  {event.provider === "ticketmaster"
                    ? "🎫 Ticketmaster"
                    : event.provider === "eventbrite"
                    ? "🎪 Eventbrite"
                    : event.provider === "jhu_events"
                    ? "🎓 JHU Events"
                    : event.provider === "baltimore_city"
                    ? "🏛️ Baltimore City"
                    : event.provider}
                </Badge>
              )}
            </div>
          )}

          {/* Price & Attendance Info - only show if price exists */}
          {event.price && (
            <div className="flex items-center justify-between text-sm mb-3">
              <div className="flex items-center gap-3">
                <span
                  className={`font-medium ${
                    event.price.isFree ? "text-green-600" : "text-[var(--fg)]"
                  }`}
                >
                  {event.price.isFree ? "Free" : `$${event.price.amount}`}
                </span>
                {event.currentAttendees && event.maxAttendees && (
                  <span className="text-muted-foreground">
                    {event.currentAttendees}/{event.maxAttendees} attending
                  </span>
                )}
              </div>
              {event.reasonBlurb && !event.friendRecommendationReason && (
                <span className="text-xs text-[var(--brand)] font-medium">
                  {event.reasonBlurb}
                </span>
              )}
            </div>
          )}

          {hasFriendHighlights && (
            <div className="mb-3 space-y-2">
              {event.friendRecommendationReason && (
                <div className="flex items-center gap-2 rounded-lg border border-blue-100 bg-blue-50 px-3 py-2 text-sm text-blue-700">
                  <Users className="w-4 h-4" />
                  <span>{event.friendRecommendationReason}</span>
                </div>
              )}
              {visibleFriendBadges.length > 0 && (
                <div className="flex flex-wrap gap-2">
                  {visibleFriendBadges.map((friend) => (
                    <Badge
                      key={friend.profileId}
                      className="text-xs bg-blue-50 text-blue-700 border-blue-200"
                    >
                      {(friend.displayName || friend.username || "Friend") +
                        " · " +
                        formatFriendStatus(friend.status)}
                    </Badge>
                  ))}
                  {hiddenFriends > 0 && (
                    <Badge className="text-xs bg-blue-50 text-blue-700 border-blue-200">
                      +{hiddenFriends} more
                    </Badge>
                  )}
                </div>
              )}
            </div>
          )}

          {/* Category Chips */}
          <div className="flex flex-wrap gap-2 mb-3">
            {event.categories.map((category) => (
              <Badge
                key={category}
                variant="outline"
                className={`text-xs ${getCategoryColor(category)}`}
              >
                {category}
              </Badge>
            ))}
          </div>

          {/* Explanation Chips */}
          {event.explanations && event.explanations.length > 0 && (
            <div className="flex flex-wrap gap-2 mb-4">
              {event.explanations.map((explanation, index) => (
                <Badge
                  key={index}
                  variant="secondary"
                  className="text-xs bg-blue-50 text-blue-700 border-blue-200 whitespace-normal break-words max-w-full"
                >
                  {explanation}
                </Badge>
              ))}
            </div>
          )}

          {/* Feedback Widget */}
          {profileId && (
            <div className="mb-4">
              <FeedbackWidget
                event={event}
                profileId={profileId}
                onFeedbackSubmitted={onFeedbackSubmitted}
                existingRating={existingFeedbackRating}
              />
            </div>
          )}

          {/* Actions Row */}
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-1">
              <Tooltip>
                <TooltipTrigger asChild>
                  <Button
                    variant="ghost"
                    size="sm"
                    className="text-muted-foreground hover:text-[var(--brand)] p-1 h-auto"
                    aria-label="Why this event?"
                  >
                    <Info className="w-4 h-4" />
                  </Button>
                </TooltipTrigger>
                <TooltipContent>
                  <p className="text-sm">
                    {event.reasonBlurb || "New & nearby this week"}
                  </p>
                </TooltipContent>
              </Tooltip>
            </div>

            <div className="flex items-center gap-1">
              {/* Interested Button */}
              <Tooltip>
                <TooltipTrigger asChild>
                  <Button
                    variant="ghost"
                    size="sm"
                    className={`p-1 h-auto focus-ring ${
                      attendanceStatus === "interested"
                        ? "text-yellow-600"
                        : "text-muted-foreground hover:text-yellow-600"
                    }`}
                    onClick={() => handleRSVP("interested")}
                    disabled={isAttendanceLoading || !profileId}
                    aria-label="Mark as interested"
                  >
                    {isAttendanceLoading && attendanceStatus === "interested" ? (
                      <Loader2 className="w-4 h-4 animate-spin" />
                    ) : (
                      <Calendar
                        className={`w-4 h-4 ${
                          attendanceStatus === "interested" ? "fill-yellow-600" : ""
                        }`}
                      />
                    )}
                  </Button>
                </TooltipTrigger>
                <TooltipContent>
                  {!profileId
                    ? "Log in to RSVP"
                    : attendanceStatus === "interested"
                    ? "Remove from interested"
                    : "Mark as interested"}
                </TooltipContent>
              </Tooltip>

              {/* Attending Button */}
              <Tooltip>
                <TooltipTrigger asChild>
                  <Button
                    variant="ghost"
                    size="sm"
                    className={`p-1 h-auto focus-ring ${
                      attendanceStatus === "attending"
                        ? "text-green-600"
                        : "text-muted-foreground hover:text-green-600"
                    }`}
                    onClick={() => handleRSVP("attending")}
                    disabled={isAttendanceLoading || !profileId}
                    aria-label="RSVP attending"
                  >
                    {isAttendanceLoading && attendanceStatus === "attending" ? (
                      <Loader2 className="w-4 h-4 animate-spin" />
                    ) : (
                      <CalendarCheck
                        className={`w-4 h-4 ${
                          attendanceStatus === "attending" ? "fill-green-600" : ""
                        }`}
                      />
                    )}
                  </Button>
                </TooltipTrigger>
                <TooltipContent>
                  {!profileId
                    ? "Log in to RSVP"
                    : attendanceStatus === "attending"
                    ? "Cancel RSVP"
                    : "RSVP to this event"}
                </TooltipContent>
              </Tooltip>

              {/* Add to Calendar Dropdown */}
              <DropdownMenu>
                <Tooltip>
                  <TooltipTrigger asChild>
                    <DropdownMenuTrigger asChild>
                      <Button
                        variant="ghost"
                        size="sm"
                        className="p-1 h-auto text-muted-foreground hover:text-[var(--brand)] focus-ring"
                        aria-label="Add to calendar"
                      >
                        <CalendarPlus className="w-4 h-4" />
                      </Button>
                    </DropdownMenuTrigger>
                  </TooltipTrigger>
                  <TooltipContent>Add to calendar</TooltipContent>
                </Tooltip>
                <DropdownMenuContent align="end">
                  <DropdownMenuItem
                    onClick={() => {
                      const calEvent = {
                        title: event.title,
                        description: event.description,
                        location: event.venue?.address || event.venue?.name || "",
                        startTime: new Date(event.startAt),
                        endTime: event.endAt ? new Date(event.endAt) : undefined,
                      };
                      window.open(getGoogleCalendarUrl(calEvent), "_blank");
                    }}
                  >
                    <Calendar className="w-4 h-4 mr-2" />
                    Google Calendar
                  </DropdownMenuItem>
                  <DropdownMenuItem
                    onClick={() => {
                      const calEvent = {
                        title: event.title,
                        description: event.description,
                        location: event.venue?.address || event.venue?.name || "",
                        startTime: new Date(event.startAt),
                        endTime: event.endAt ? new Date(event.endAt) : undefined,
                      };
                      downloadICSFile(
                        calEvent,
                        `${event.title.replace(/[^a-z0-9]/gi, "_")}.ics`
                      );
                    }}
                  >
                    <DownloadCloud className="w-4 h-4 mr-2" />
                    Download .ics
                  </DropdownMenuItem>
                </DropdownMenuContent>
              </DropdownMenu>

              {/* Bookmark Button */}
              <Tooltip>
                <TooltipTrigger asChild>
                  <Button
                    variant="ghost"
                    size="sm"
                    className="text-muted-foreground hover:text-[var(--brand)] p-1 h-auto focus-ring"
                    onClick={handleBookmarkToggle}
                    disabled={isBookmarkLoading || !profileId}
                    aria-pressed={isBookmarked}
                    aria-label={
                      isBookmarked ? "Remove from bookmarks" : "Add to bookmarks"
                    }
                  >
                    {isBookmarkLoading ? (
                      <Loader2 className="w-4 h-4 animate-spin" />
                    ) : (
                      <Bookmark
                        className={`w-4 h-4 ${
                          isBookmarked
                            ? "fill-[var(--brand)] text-[var(--brand)]"
                            : ""
                        }`}
                      />
                    )}
                  </Button>
                </TooltipTrigger>
                <TooltipContent>
                  {!profileId
                    ? "Log in to bookmark events"
                    : isBookmarked
                    ? "Remove from My Collections"
                    : "Add to My Collections"}
                </TooltipContent>
              </Tooltip>

              {/* Reminder Button */}
              <Tooltip>
                <TooltipTrigger asChild>
                  <Button
                    variant="ghost"
                    size="sm"
                    className={`p-1 h-auto focus-ring ${
                      hasReminder
                        ? "text-[var(--brand)]"
                        : "text-muted-foreground hover:text-[var(--brand)]"
                    }`}
                    onClick={handleReminderClick}
                    disabled={isReminderLoading || !profileId}
                    aria-pressed={hasReminder}
                    aria-label={
                      hasReminder ? "Remove reminder" : "Set reminder"
                    }
                  >
                    {isReminderLoading ? (
                      <Loader2 className="w-4 h-4 animate-spin" />
                    ) : hasReminder ? (
                      <Bell className="w-4 h-4 fill-[var(--brand)]" />
                    ) : (
                      <BellOff className="w-4 h-4" />
                    )}
                  </Button>
                </TooltipTrigger>
                <TooltipContent>
                  {!profileId
                    ? "Log in to set reminders"
                    : hasReminder
                    ? `Remove reminder (${formatReminderTime(reminderMinutes)} before event)`
                    : "Set reminder - Choose your preferred time"}
                </TooltipContent>
              </Tooltip>
            </div>
          </div>
        </CardContent>
      </article>

      {/* Reminder Dialog */}
      <ReminderDialog
        open={isReminderDialogOpen}
        onOpenChange={setIsReminderDialogOpen}
        onConfirm={handleSetReminder}
        currentReminderMinutes={reminderMinutes}
        eventTitle={event.title}
        eventStartTime={event.startAt}
        isLoading={isReminderLoading}
      />
    </TooltipProvider>
  );
}

// Skeleton component
export function EventCardSkeleton() {
  return (
    <Card className="shadow-soft rounded-card overflow-hidden bg-white border border-border/50">
      <div className="aspect-video skeleton-shimmer" />
      <CardContent className="p-5">
        <div className="space-y-3">
          <div className="h-6 bg-gray-200 rounded skeleton-shimmer" />
          <div className="h-4 bg-gray-200 rounded w-3/4 skeleton-shimmer" />
          <div className="flex gap-2">
            <div className="h-5 bg-gray-200 rounded-full w-16 skeleton-shimmer" />
            <div className="h-5 bg-gray-200 rounded-full w-20 skeleton-shimmer" />
          </div>
          <div className="flex justify-between items-center">
            <div className="h-4 bg-gray-200 rounded w-4 skeleton-shimmer" />
            <div className="h-4 bg-gray-200 rounded w-4 skeleton-shimmer" />
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
