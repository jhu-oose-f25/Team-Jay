'use client';

import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from '@/components/ui/tooltip';
import { Info } from 'lucide-react';

interface WhyThisProps {
  reason: string;
  className?: string;
}

export function WhyThisExplainer({ reason, className = '' }: WhyThisProps) {
  return (
    <TooltipProvider>
      <Tooltip>
        <TooltipTrigger asChild>
          <button
            className={`text-muted-foreground hover:text-[var(--brand)] transition-colors focus-ring rounded-sm p-1 ${className}`}
            aria-label="Why this event?"
          >
            <Info className="w-4 h-4" />
          </button>
        </TooltipTrigger>
        <TooltipContent>
          <p className="text-sm max-w-xs">
            {reason}
          </p>
        </TooltipContent>
      </Tooltip>
    </TooltipProvider>
  );
}
