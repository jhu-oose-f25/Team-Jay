import { format, isToday, isTomorrow, isThisWeek, isWeekend } from 'date-fns';

export function formatDateRange(startAt: string, endAt?: string): string {
  const start = new Date(startAt);
  const end = endAt ? new Date(endAt) : null;
  
  const dayFormat = isToday(start) ? 'Today' : 
                   isTomorrow(start) ? 'Tomorrow' :
                   format(start, 'EEE, MMM d');
  
  const timeFormat = format(start, 'h:mm a');
  const endTime = end ? format(end, 'h:mm a') : null;
  
  if (endTime && endTime !== timeFormat) {
    return `${dayFormat} · ${timeFormat}–${endTime}`;
  }
  
  return `${dayFormat} · ${timeFormat}`;
}

export function formatDistance(mi?: number): string {
  if (!mi) return '';
  return `${Math.round(mi)} mi`;
}

export function isSoon(startAt: string): boolean {
  const start = new Date(startAt);
  const now = new Date();
  const diffHours = (start.getTime() - now.getTime()) / (1000 * 60 * 60);
  return diffHours <= 24 && diffHours > 0;
}
