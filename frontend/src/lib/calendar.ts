export interface CalendarEvent {
  title: string;
  description?: string;
  location?: string;
  startTime: Date;
  endTime?: Date;
  url?: string;
}

/**
 * Generate an ICS (iCalendar) file content for an event
 * This can be used to add events to Apple Calendar, Outlook, etc.
 */
export function generateICSFile(event: CalendarEvent): string {
  const formatDate = (date: Date): string => {
    return date.toISOString().replace(/[-:]/g, '').split('.')[0] + 'Z';
  };

  const escapeText = (text: string): string => {
    return text.replace(/[,;\\]/g, '\\$&').replace(/\n/g, '\\n');
  };

  const ics = [
    'BEGIN:VCALENDAR',
    'VERSION:2.0',
    'PRODID:-//Baltimore Events//Event Calendar//EN',
    'CALSCALE:GREGORIAN',
    'METHOD:PUBLISH',
    'BEGIN:VEVENT',
    `UID:${Date.now()}@baltimoreevents.com`,
    `DTSTAMP:${formatDate(new Date())}`,
    `DTSTART:${formatDate(event.startTime)}`,
    event.endTime ? `DTEND:${formatDate(event.endTime)}` : '',
    `SUMMARY:${escapeText(event.title)}`,
    event.description ? `DESCRIPTION:${escapeText(event.description)}` : '',
    event.location ? `LOCATION:${escapeText(event.location)}` : '',
    event.url ? `URL:${event.url}` : '',
    'STATUS:CONFIRMED',
    'SEQUENCE:0',
    'TRANSP:OPAQUE',
    'END:VEVENT',
    'END:VCALENDAR'
  ].filter(line => line).join('\r\n');

  return ics;
}

/**
 * Download an ICS file for the event
 * This will prompt the user to save or open the calendar file
 */
export function downloadICSFile(event: CalendarEvent, filename: string = 'event.ics'): void {
  const icsContent = generateICSFile(event);
  const blob = new Blob([icsContent], { type: 'text/calendar;charset=utf-8' });
  const link = document.createElement('a');
  link.href = URL.createObjectURL(blob);
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(link.href);
}

/**
 * Generate a Google Calendar URL for the event
 * Opens in a new tab and allows the user to add the event to their Google Calendar
 */
export function getGoogleCalendarUrl(event: CalendarEvent): string {
  const formatGoogleDate = (date: Date): string => {
    return date.toISOString().replace(/[-:]/g, '').split('.')[0] + 'Z';
  };

  const endTime = event.endTime || new Date(event.startTime.getTime() + 60 * 60 * 1000); // Default 1 hour if no end time

  const params = new URLSearchParams({
    action: 'TEMPLATE',
    text: event.title,
    dates: `${formatGoogleDate(event.startTime)}/${formatGoogleDate(endTime)}`,
    details: event.description || '',
    location: event.location || '',
  });

  if (event.url) {
    params.set('details', `${event.description || ''}\n\nMore info: ${event.url}`);
  }

  return `https://calendar.google.com/calendar/render?${params.toString()}`;
}

/**
 * Generate an Apple Calendar (iCloud) URL for the event
 * Note: This uses the webcal protocol which may not work in all browsers
 */
export function getAppleCalendarUrl(event: CalendarEvent): string {
  // Apple Calendar can open ICS files, so we generate one and use a data URL
  const icsContent = generateICSFile(event);
  const blob = new Blob([icsContent], { type: 'text/calendar' });
  return URL.createObjectURL(blob);
}

/**
 * Generate an Outlook.com Calendar URL for the event
 */
export function getOutlookCalendarUrl(event: CalendarEvent): string {
  const formatOutlookDate = (date: Date): string => {
    return date.toISOString();
  };

  const endTime = event.endTime || new Date(event.startTime.getTime() + 60 * 60 * 1000);

  const params = new URLSearchParams({
    path: '/calendar/action/compose',
    rru: 'addevent',
    subject: event.title,
    startdt: formatOutlookDate(event.startTime),
    enddt: formatOutlookDate(endTime),
    body: event.description || '',
    location: event.location || '',
  });

  return `https://outlook.live.com/calendar/0/deeplink/compose?${params.toString()}`;
}
