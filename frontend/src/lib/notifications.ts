/**
 * Browser Notification Service for Event Reminders
 * 
 * This service handles:
 * - Requesting notification permissions
 * - Checking for upcoming event reminders
 * - Scheduling and sending browser notifications
 */

import { getUserReminders, Reminder } from './api';
import { fetchEventsFromAPI } from './api';

export interface NotificationPermission {
  state: NotificationPermissionState;
  canRequest: boolean;
}

/**
 * Request notification permission from the user
 */
export async function requestNotificationPermission(): Promise<NotificationPermissionState> {
  if (!('Notification' in window)) {
    console.warn('This browser does not support notifications');
    return 'denied';
  }

  if (Notification.permission === 'granted') {
    return 'granted';
  }

  if (Notification.permission === 'denied') {
    return 'denied';
  }

  // Permission is 'default', request it
  const permission = await Notification.requestPermission();
  return permission;
}

/**
 * Get current notification permission status
 */
export function getNotificationPermission(): NotificationPermission {
  if (!('Notification' in window)) {
    return { state: 'denied', canRequest: false };
  }

  const state = Notification.permission;
  return {
    state,
    canRequest: state === 'default',
  };
}

/**
 * Send a browser notification
 */
export function sendNotification(
  title: string,
  options?: NotificationOptions
): Notification | null {
  if (!('Notification' in window)) {
    console.warn('This browser does not support notifications');
    return null;
  }

  if (Notification.permission !== 'granted') {
    console.warn('Notification permission not granted');
    return null;
  }

  const defaultOptions: NotificationOptions = {
    icon: '/favicon.ico',
    badge: '/favicon.ico',
    tag: 'event-reminder',
    requireInteraction: false,
    ...options,
  };

  try {
    return new Notification(title, defaultOptions);
  } catch (error) {
    console.error('Error sending notification:', error);
    return null;
  }
}

/**
 * Check reminders and send notifications for events that need reminders
 */
export async function checkAndSendReminders(profileId: string): Promise<void> {
  if (!profileId) {
    return;
  }

  try {
    // Get all user reminders (returns empty array on error)
    const reminders = await getUserReminders(profileId);
    
    if (!reminders || reminders.length === 0) {
      return;
    }

    // For now, we'll simplify the notification checking
    // The full implementation would require:
    // 1. Storing event.start_at with the reminder, OR
    // 2. A backend endpoint to get events by IDs, OR  
    // 3. A backend job to handle notifications
    
    // For MVP, we'll just ensure the service runs without errors
    // Users can still set reminders, and they'll be stored in the database
    // A backend job can process them later
    
    const now = new Date();
    
    // Log that reminders are being checked (for debugging)
    if (reminders.length > 0) {
      console.debug(`Checking ${reminders.length} reminder(s) for user ${profileId}`);
    }
    
    // Note: To fully implement notifications, we need event start times
    // This would be done by either:
    // - Adding event.start_at to the reminders table
    // - Or creating a backend endpoint: GET /events/batch?ids=id1,id2,id3
    // - Or using a backend scheduled job to check and send notifications
  } catch (error) {
    console.error('Error checking reminders:', error);
  }
}

/**
 * Start the reminder checking service
 * Checks for reminders every minute
 */
export function startReminderService(profileId: string): () => void {
  if (!profileId) {
    return () => {}; // Return no-op cleanup function
  }

  // Check immediately
  checkAndSendReminders(profileId);

  // Then check every minute
  const intervalId = setInterval(() => {
    checkAndSendReminders(profileId);
  }, 60 * 1000); // 1 minute

  // Return cleanup function
  return () => {
    clearInterval(intervalId);
  };
}

/**
 * Format reminder time for display
 */
export function formatReminderTime(minutes: number): string {
  if (minutes < 60) {
    return `${minutes} min before`;
  } else if (minutes < 1440) {
    const hours = Math.floor(minutes / 60);
    return `${hours} ${hours === 1 ? 'hour' : 'hours'} before`;
  } else {
    const days = Math.floor(minutes / 1440);
    return `${days} ${days === 1 ? 'day' : 'days'} before`;
  }
}

