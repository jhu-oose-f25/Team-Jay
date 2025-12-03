/**
 * Browser Notification Service for Event Reminders
 * 
 * This service handles:
 * - Requesting notification permissions
 * - Checking for upcoming event reminders
 * - Scheduling and sending browser notifications
 */

import { getUserReminders, Reminder, fetchEventsByIds } from './api';

// Import API_BASE_URL from api.ts
import { API_BASE_URL } from './api';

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

    // Filter out reminders that have already been notified
    const activeReminders = reminders.filter(r => !r.notified);
    if (activeReminders.length === 0) {
      return;
    }

    // Get event IDs
    const eventIds = activeReminders.map(r => r.event_id);
    
    // Fetch event details
    const events = await fetchEventsByIds(eventIds);
    if (events.length === 0) {
      // Log if we have reminders but no events found (for debugging)
      if (activeReminders.length > 0) {
        console.warn(`No events found for ${activeReminders.length} reminder(s). Event IDs:`, eventIds);
      }
      return;
    }

    // Create a map of event_id -> event for quick lookup
    const eventMap = new Map(events.map(e => [e.id, e]));

    const now = new Date();
    const remindersToNotify: Array<{ reminder: Reminder; event: typeof events[0] }> = [];

    // Check each reminder to see if it's time to send
    for (const reminder of activeReminders) {
      const event = eventMap.get(reminder.event_id);
      if (!event) continue;

      const eventStart = new Date(event.startAt);
      const reminderTime = new Date(eventStart.getTime() - reminder.reminder_minutes * 60 * 1000);

      // Check if reminder time has passed (with 1 minute tolerance)
      const timeDiff = now.getTime() - reminderTime.getTime();
      if (timeDiff >= 0 && timeDiff < 2 * 60 * 1000) { // Within 2 minutes of reminder time
        remindersToNotify.push({ reminder, event });
      }
    }

    // Send notifications for reminders that are due
    for (const { reminder, event } of remindersToNotify) {
      // Send browser notification
      const notificationTitle = `Event Reminder: ${event.title}`;
      const eventStartTime = new Date(event.startAt);
      const timeStr = eventStartTime.toLocaleString('en-US', {
        weekday: 'short',
        month: 'short',
        day: 'numeric',
        hour: 'numeric',
        minute: '2-digit',
      });
      
      const venueInfo = event.venue?.name || event.venue?.city || event.city || 'Location TBD';
      
      sendNotification(notificationTitle, {
        body: `${event.title} starts ${formatReminderTime(reminder.reminder_minutes)} (${timeStr})\n${venueInfo}`,
        icon: '/favicon.ico',
        tag: `reminder-${reminder.id}`,
        requireInteraction: false,
      });

      // Also show browser alert
      const alertMessage = `🔔 Event Reminder\n\n${event.title}\n\nStarts: ${timeStr}\nLocation: ${venueInfo}`;
      alert(alertMessage);

      // Call backend to send email and mark as notified
      try {
        await fetch(`${API_BASE_URL}/profiles/${profileId}/reminders/${reminder.event_id}/notify`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
        }).catch(err => {
          console.warn('Failed to notify backend (email may not be sent):', err);
        });
      } catch (err) {
        console.warn('Error calling notify endpoint:', err);
      }
    }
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

