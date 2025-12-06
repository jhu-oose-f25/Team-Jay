'use client';

import { useState, useEffect } from 'react';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Star, Loader2 } from 'lucide-react';
import { submitFeedback, getUserFeedback, FeedbackCreate } from '@/lib/api';
import { EventItem } from '@/types/event';

interface FeedbackWidgetProps {
  event: EventItem;
  profileId: string;
  onFeedbackSubmitted?: () => void;
  existingRating?: number | null; // Pass existing feedback if already submitted
}

export function FeedbackWidget({ event, profileId, onFeedbackSubmitted, existingRating }: FeedbackWidgetProps) {
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submittedRating, setSubmittedRating] = useState<number | null>(existingRating ?? null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  // Load existing feedback on mount
  useEffect(() => {
    const loadExistingFeedback = async () => {
      if (!profileId || !event.id) {
        setIsLoading(false);
        return;
      }

      try {
        const feedbackList = await getUserFeedback(profileId);
        const existingFeedback = feedbackList.find(f => f.event_id === event.id);
        
        if (existingFeedback) {
          setSubmittedRating(existingFeedback.rating);
        }
      } catch (err) {
        console.error('Failed to load existing feedback:', err);
      } finally {
        setIsLoading(false);
      }
    };

    loadExistingFeedback();
  }, [profileId, event.id]);

  // Update submittedRating when existingRating prop changes
  useEffect(() => {
    if (existingRating !== undefined) {
      setSubmittedRating(existingRating);
    }
  }, [existingRating]);

  const handleRating = async (rating: number) => {
    try {
      setIsSubmitting(true);
      setError(null);

      const feedbackData: FeedbackCreate = {
        profile_id: profileId,
        event_id: event.id,
        rating,
        would_recommend: rating >= 4
      };

      await submitFeedback(feedbackData);
      setSubmittedRating(rating);
      onFeedbackSubmitted?.();
    } catch (err) {
      console.error('Failed to submit feedback:', err);
      setError('Failed to submit feedback. Please try again.');
    } finally {
      setIsSubmitting(false);
    }
  };


  if (isLoading) {
    return (
      <Card className="p-3">
        <div className="flex items-center justify-center gap-2 text-gray-500">
          <Loader2 className="h-4 w-4 animate-spin" />
          <span className="text-sm">Loading...</span>
        </div>
      </Card>
    );
  }

  if (submittedRating) {
    return (
      <Card className="p-3 bg-green-50 border-green-200">
        <div className="flex items-center gap-2 text-green-700">
          <Star className="h-4 w-4 fill-yellow-400 text-yellow-400" />
          <span className="text-sm font-medium">
            Thanks for your feedback! ({submittedRating}/5)
          </span>
        </div>
      </Card>
    );
  }

  return (
    <Card className="p-3">
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <span className="text-sm font-medium">How was this event?</span>
          {error && (
            <Badge variant="destructive" className="text-xs">
              Error
            </Badge>
          )}
        </div>

        {error && (
          <p className="text-xs text-red-600">{error}</p>
        )}

        <div className="flex items-center justify-center gap-1">
          {[1, 2, 3, 4, 5].map((rating) => (
            <Button
              key={rating}
              onClick={() => {
                console.log(`Star ${rating} clicked`);
                handleRating(rating);
              }}
              disabled={isSubmitting}
              variant="ghost"
              size="sm"
              className="h-8 w-8 p-0"
            >
              <Star 
                className="h-4 w-4 text-yellow-400" 
              />
            </Button>
          ))}
        </div>
      </div>
    </Card>
  );
}
