'use client';

import { useEffect } from 'react';
import { updateLastActivity } from '@/lib/auth-session';

/**
 * Component that tracks user activity and updates the last activity timestamp
 * This ensures the session doesn't expire while the user is actively using the app
 */
export function ActivityTracker() {
  useEffect(() => {
    // Update activity on mount
    updateLastActivity();

    // Track various user interactions
    const events = [
      'mousedown',
      'mousemove',
      'keypress',
      'scroll',
      'touchstart',
      'click',
    ];

    // Throttle activity updates to avoid excessive localStorage writes
    let lastUpdate = 0;
    const throttleMs = 60000; // Update at most once per minute

    const handleActivity = () => {
      const now = Date.now();
      if (now - lastUpdate >= throttleMs) {
        updateLastActivity();
        lastUpdate = now;
      }
    };

    // Add event listeners
    events.forEach(event => {
      window.addEventListener(event, handleActivity, { passive: true });
    });

    // Cleanup
    return () => {
      events.forEach(event => {
        window.removeEventListener(event, handleActivity);
      });
    };
  }, []);

  return null; // This component doesn't render anything
}

