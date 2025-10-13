'use client';

import { useState } from 'react';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { ThumbsUp, ThumbsDown, Star, Loader2 } from 'lucide-react';
import { submitFeedback, FeedbackCreate } from '@/lib/api';
import { EventItem } from '@/types/event';

interface FeedbackWidgetProps {
  event: EventItem;
  profileId: string;
  onFeedbackSubmitted?: () => void;
}

export function FeedbackWidget({ event, profileId, onFeedbackSubmitted }: FeedbackWidgetProps) {
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submittedRating, setSubmittedRating] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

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

  const handleThumbsUp = () => {
    console.log('Thumbs up clicked');
    handleRating(5);
  };
  
  const handleThumbsDown = () => {
    console.log('Thumbs down clicked');
    handleRating(1);
  };

  if (submittedRating) {
    return (
      <Card className="p-3 bg-green-50 border-green-200">
        <div className="flex items-center gap-2 text-green-700">
          <Star className="h-4 w-4 fill-current" />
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

        <div className="flex items-center gap-2">
          <Button
            onClick={handleThumbsUp}
            disabled={isSubmitting}
            variant="outline"
            size="sm"
            className="flex-1"
          >
            {isSubmitting ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <>
                <ThumbsUp className="h-4 w-4 mr-1" />
                Good
              </>
            )}
          </Button>

          <Button
            onClick={handleThumbsDown}
            disabled={isSubmitting}
            variant="outline"
            size="sm"
            className="flex-1"
          >
            {isSubmitting ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <>
                <ThumbsDown className="h-4 w-4 mr-1" />
                Not for me
              </>
            )}
          </Button>
        </div>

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
                className={`h-4 w-4 ${
                  rating <= 3 ? 'text-gray-400' : 'text-yellow-400'
                }`} 
              />
            </Button>
          ))}
        </div>
      </div>
    </Card>
  );
}
