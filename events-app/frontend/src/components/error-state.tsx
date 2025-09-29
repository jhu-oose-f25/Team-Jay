'use client';

import { Button } from '@/components/ui/button';
import { AlertCircle, RefreshCw } from 'lucide-react';

interface ErrorStateProps {
  title?: string;
  description?: string;
  onRetry?: () => void;
}

export function ErrorState({ 
  title = "Something went wrong", 
  description = "We couldn't load the events. Please try again.",
  onRetry
}: ErrorStateProps) {
  return (
    <div className="text-center py-16">
      <div className="text-6xl mb-4 text-red-500">
        <AlertCircle className="w-16 h-16 mx-auto" />
      </div>
      <h3 className="text-xl font-display font-bold text-[var(--fg)] mb-2">
        {title}
      </h3>
      <p className="text-muted-foreground mb-6">
        {description}
      </p>
      {onRetry && (
        <Button
          onClick={onRetry}
          className="bg-[var(--brand)] hover:bg-[var(--brand-600)] text-white focus-ring"
        >
          <RefreshCw className="w-4 h-4 mr-2" />
          Try again
        </Button>
      )}
    </div>
  );
}
