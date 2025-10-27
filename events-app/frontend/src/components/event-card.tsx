'use client';

import { useState } from 'react';
import Image from 'next/image';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from '@/components/ui/tooltip';
import { Bookmark, Info, MapPin, Clock } from 'lucide-react';
import { EventItem } from '@/types/event';
import { FeedbackWidget } from './feedback-widget';
import { useProfile } from '@/contexts/profile-context';

interface EventCardProps {
  event: EventItem;
  onFeedbackSubmitted?: () => void;
}

const categoryEmojis: Record<string, string> = {
  Music: '🎵',
  Arts: '🎨',
  'Arts & Theatre': '🎭',
  Academic: '🎓',
  Sports: '⚽',
  Volunteering: '🤝',
  Tech: '💻',
  Social: '🗣️',
  Outdoors: '🌿',
  Miscellaneous: '📋',
  Other: '⭐'
};

const categoryColors: Record<string, string> = {
  Music: 'bg-[var(--brand)]/10 text-[var(--brand)] border-[var(--brand)]/20',
  Arts: 'bg-[var(--lavender)]/10 text-[var(--lavender)] border-[var(--lavender)]/20',
  'Arts & Theatre': 'bg-purple-100 text-purple-700 border-purple-200',
  Academic: 'bg-blue-100 text-blue-700 border-blue-200',
  Sports: 'bg-green-100 text-green-700 border-green-200',
  Volunteering: 'bg-[var(--mint)]/10 text-[var(--mint)] border-[var(--mint)]/20',
  Tech: 'bg-blue-100 text-blue-700 border-blue-200',
  Social: 'bg-[var(--accent)]/10 text-[var(--accent)] border-[var(--accent)]/20',
  Outdoors: 'bg-green-100 text-green-700 border-green-200',
  Miscellaneous: 'bg-gray-100 text-gray-700 border-gray-200',
  Other: 'bg-gray-100 text-gray-700 border-gray-200'
};

export function EventCard({ event, onFeedbackSubmitted }: EventCardProps) {
  const [isBookmarked, setIsBookmarked] = useState(false);
  const { profileId } = useProfile();

  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    const now = new Date();

    // Format time
    const time = date.toLocaleTimeString('en-US', {
      hour: 'numeric',
      minute: '2-digit',
      hour12: true,
      timeZone: 'America/New_York' // Baltimore timezone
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
      const dayOfWeek = date.toLocaleDateString('en-US', { 
        weekday: 'long',
        timeZone: 'America/New_York'
      });
      return `${dayOfWeek} • ${time}`;
    } else {
      // For events outside current week, show full date
      const fullDate = date.toLocaleDateString('en-US', {
        month: 'numeric',
        day: 'numeric',
        year: 'numeric',
        timeZone: 'America/New_York'
      });
      return `${fullDate} • ${time}`;
    }
  };

  const formatDistance = (miles?: number) => {
    if (!miles) return '';
    return `${miles.toFixed(1)} mi`;
  };

  const getCategoryEmoji = (categories: string[]) => {
    return categoryEmojis[categories[0]] || '⭐';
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
          {event.thumbnailUrl ? (
            <Image
              src={event.thumbnailUrl}
              alt={`${event.title} event`}
              fill
              className="object-cover group-hover:scale-105 transition-transform duration-300"
            />
          ) : (
            <div
              className="w-full h-full flex items-center justify-center text-6xl bg-gradient-to-br from-[var(--brand)]/20 to-[var(--accent)]/20"
              role="img"
              aria-label={`${event.categories[0]} event category`}
            >
              {getCategoryEmoji(event.categories)}
            </div>
          )}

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
            <span className="font-medium">
              {event.venue?.name}
            </span>
            {((event.venue?.addressShort || event.venue?.city)) && (
              <>
                <span className="mx-2">·</span>
                <span className="flex items-center">
                  <MapPin className="w-3 h-3 mr-1" />
                  {event.venue?.addressShort || event.venue?.city}
                </span>
              </>
            )}
            {event.distanceMiles && (
              <>
                <span className="mx-2">·</span>
                <span>{formatDistance(event.distanceMiles)}</span>
              </>
            )}
          </div>

          {/* Organizer Info - only show if organizer exists */}
          {event.organizer && (
            <div className="flex items-center justify-between text-xs text-muted-foreground mb-3">
              <div className="flex items-center">
                <span>by {event.organizer.name}</span>
                {event.organizer.verified && (
                  <Badge variant="outline" className="ml-2 text-xs bg-green-50 text-green-700 border-green-200">
                    ✓ Verified
                  </Badge>
                )}
              </div>
              {event.provider && (
                <Badge variant="outline" className="text-xs bg-blue-50 text-blue-700 border-blue-200">
                  {event.provider === 'ticketmaster' ? '🎫 Ticketmaster' :
                   event.provider === 'eventbrite' ? '🎪 Eventbrite' :
                   event.provider === 'jhu_events' ? '🎓 JHU Events' :
                   event.provider === 'baltimore_city' ? '🏛️ Baltimore City' :
                   event.provider}
                </Badge>
              )}
            </div>
          )}

          {/* Price & Attendance Info - only show if price exists */}
          {event.price && (
            <div className="flex items-center justify-between text-sm mb-3">
              <div className="flex items-center gap-3">
                <span className={`font-medium ${event.price.isFree ? 'text-green-600' : 'text-[var(--fg)]'}`}>
                  {event.price.isFree ? 'Free' : `$${event.price.amount}`}
                </span>
                {event.currentAttendees && event.maxAttendees && (
                  <span className="text-muted-foreground">
                    {event.currentAttendees}/{event.maxAttendees} attending
                  </span>
                )}
              </div>
              {event.reasonBlurb && (
                <span className="text-xs text-[var(--brand)] font-medium">
                  {event.reasonBlurb}
                </span>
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
                  className="text-xs bg-blue-50 text-blue-700 border-blue-200"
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
              />
            </div>
          )}

          {/* Actions Row */}
          <div className="flex items-center justify-between">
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

            <Button
              variant="ghost"
              size="sm"
              className="text-muted-foreground hover:text-[var(--brand)] p-1 h-auto focus-ring"
              onClick={() => setIsBookmarked(!isBookmarked)}
              aria-pressed={isBookmarked}
              aria-label={isBookmarked ? "Remove from bookmarks" : "Add to bookmarks"}
            >
              <Bookmark
                className={`w-4 h-4 ${isBookmarked ? 'fill-[var(--brand)] text-[var(--brand)]' : ''}`}
              />
            </Button>
          </div>
        </CardContent>
      </article>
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
