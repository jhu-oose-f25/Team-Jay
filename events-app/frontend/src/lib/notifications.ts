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

// Store the interval ID so we can clear it later
let reminderInterval: NodeJS.Timeout | null = null;

export interface NotificationPermissionStatus {
  state: 'default' | 'granted' | 'denied';
  canRequest: boolean;
}

/**
 * Request notification permission from the user
 */
export async function requestNotificationPermission(): Promise<'default' | 'granted' | 'denied'> {
  if (typeof window === 'undefined' || !('Notification' in window)) {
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
export function getNotificationPermission(): NotificationPermissionStatus {
  if (typeof window === 'undefined' || !('Notification' in window)) {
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
  if (typeof window === 'undefined' || !('Notification' in window)) {
    console.warn('This browser does not support notifications');
    return null;
  }

  if (Notification.permission !== 'granted') {
    console.warn('Notification permission not granted');
    return null;
  }

  try {
    const notification = new Notification(title, options);
    return notification;
  } catch (error) {
    console.error('Failed to send notification:', error);
    return null;
  }
}

/**
 * Check reminders and send notifications for upcoming events
 */
export async function checkAndSendReminders(profileId: string): Promise<void> {
  if (!profileId) {
    return;
  }

  try {
    // Get all reminders for this user
    const reminders = await getUserReminders(profileId);
    
    if (!reminders || reminders.length === 0) {
      return;
    }

    // Filter for reminders that haven't been notified yet
    const activeReminders = reminders.filter(r => !r.notified);
    if (activeReminders.length === 0) {
      return;
    }

    // Get event IDs from active reminders
    const eventIds = activeReminders.map(r => r.event_id);
    
    // Fetch event details using batch API
    const events = await fetchEventsByIds(eventIds);
    if (events.length === 0) {
      return;
    }

    // Create a map for quick event lookup
    const eventMap = new Map(events.map(e => [e.id, e]));

    const now = new Date();
    const remindersToNotify: Array<{ reminder: Reminder; event: typeof events[0] }> = [];

    // Check each reminder to see if it's time to notify
    for (const reminder of activeReminders) {
      const event = eventMap.get(reminder.event_id);
      if (!event) continue;

      const eventStart = new Date(event.startAt);
      const reminderTime = new Date(eventStart.getTime() - reminder.reminder_minutes * 60 * 1000);

      // Check if we're within the reminder window (current time >= reminder time and < 2 minutes past)
      const timeDiff = now.getTime() - reminderTime.getTime();
      if (timeDiff >= 0 && timeDiff < 2 * 60 * 1000) { // Within 2 minutes of reminder time
        remindersToNotify.push({ reminder, event });
      }
    }

    // Send notifications for all reminders that are due
    for (const { reminder, event } of remindersToNotify) {
      const notificationTitle = `Event Reminder: ${event.title}`;
      const eventStartTime = new Date(event.startAt);
      const timeStr = eventStartTime.toLocaleString('en-US', {
        weekday: 'short',
        month: 'short',
        day: 'numeric',
        hour: 'numeric',
        minute: '2-digit',
      });
      
      const venueInfo = event.venue?.name || event.venue?.city || 'Location TBD';
      
      // Send browser notification
      sendNotification(notificationTitle, {
        body: `${event.title} starts ${formatReminderTime(reminder.reminder_minutes)} (${timeStr})\n${venueInfo}`,
        icon: '/favicon.ico',
        tag: `reminder-${reminder.id}`,
        requireInteraction: false,
      });

      // Also show an alert for immediate visibility
      const alertMessage = `🔔 Event Reminder\n\n${event.title}\n\nStarts: ${timeStr}\nLocation: ${venueInfo}`;
      alert(alertMessage);

      // Mark reminder as notified in the backend
      try {
        await fetch(`${API_BASE_URL}/profiles/${profileId}/reminders/${reminder.event_id}/notify`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
        });
        console.log(`Reminder ${reminder.id} for event ${reminder.event_id} marked as notified.`);
      } catch (error) {
        console.error(`Failed to mark reminder ${reminder.id} as notified or send email:`, error);
        // Continue even if marking as notified fails
      }
    }
  } catch (error) {
    console.error('Error checking reminders:', error);
  }
}

/**
 * Start the reminder checking service
 */
export function startReminderService(profileId: string): void {
  if (!profileId) {
    console.warn('Cannot start reminder service without profile ID');
    return;
  }

  // Clear any existing interval
  if (reminderInterval) {
    clearInterval(reminderInterval);
  }

  // Check immediately
  checkAndSendReminders(profileId);

  // Then check every minute
  reminderInterval = setInterval(() => {
    checkAndSendReminders(profileId);
  }, 60 * 1000); // Check every minute

  console.log('Reminder service started for profile:', profileId);
}

/**
 * Stop the reminder checking service
 */
export function stopReminderService(): void {
  if (reminderInterval) {
    clearInterval(reminderInterval);
    reminderInterval = null;
    console.log('Reminder service stopped');
  }
}

/**
 * Format reminder time in human-readable format
 */
export function formatReminderTime(minutes: number): string {
  if (minutes < 60) {
    return `in ${minutes} minute${minutes !== 1 ? 's' : ''}`;
  }
  
  const hours = Math.floor(minutes / 60);
  const remainingMinutes = minutes % 60;
  
  if (remainingMinutes === 0) {
    return `in ${hours} hour${hours !== 1 ? 's' : ''}`;
  }
  
  return `in ${hours} hour${hours !== 1 ? 's' : ''} ${remainingMinutes} minute${remainingMinutes !== 1 ? 's' : ''}`;
}
