'use client';

import { useState } from 'react';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Label } from '@/components/ui/label';
import { RadioGroup, RadioGroupItem } from '@/components/ui/radio-group';
import { Bell, Mail, Smartphone, CheckCircle2 } from 'lucide-react';

interface ReminderOption {
  minutes: number;
  label: string;
  description: string;
}

const REMINDER_OPTIONS: ReminderOption[] = [
  { minutes: 15, label: '15 minutes before', description: 'Quick reminder' },
  { minutes: 30, label: '30 minutes before', description: 'Short notice' },
  { minutes: 60, label: '1 hour before', description: 'Standard reminder' },
  { minutes: 120, label: '2 hours before', description: 'Early notice' },
  { minutes: 1440, label: '1 day before', description: 'Day before' },
  { minutes: 2880, label: '2 days before', description: 'Advance notice' },
];

interface ReminderDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onConfirm: (minutes: number) => Promise<void>;
  currentReminderMinutes?: number | null;
  eventTitle: string;
  eventStartTime: string;
  isLoading?: boolean;
}

export function ReminderDialog({
  open,
  onOpenChange,
  onConfirm,
  currentReminderMinutes,
  eventTitle,
  eventStartTime,
  isLoading = false,
}: ReminderDialogProps) {
  const [selectedMinutes, setSelectedMinutes] = useState<number>(
    currentReminderMinutes || 60
  );

  const handleConfirm = async () => {
    await onConfirm(selectedMinutes);
    onOpenChange(false);
  };

  const formatReminderTime = (minutes: number): string => {
    if (minutes < 60) {
      return `${minutes} minute${minutes !== 1 ? 's' : ''}`;
    } else if (minutes < 1440) {
      const hours = minutes / 60;
      return `${hours} hour${hours !== 1 ? 's' : ''}`;
    } else {
      const days = minutes / 1440;
      return `${days} day${days !== 1 ? 's' : ''}`;
    }
  };

  const formatEventTime = (dateString: string): string => {
    const date = new Date(dateString);
    return date.toLocaleString('en-US', {
      weekday: 'long',
      month: 'long',
      day: 'numeric',
      year: 'numeric',
      hour: 'numeric',
      minute: '2-digit',
    });
  };

  const calculateReminderTime = (minutes: number): string => {
    const eventDate = new Date(eventStartTime);
    const reminderDate = new Date(eventDate.getTime() - minutes * 60 * 1000);
    return reminderDate.toLocaleString('en-US', {
      month: 'short',
      day: 'numeric',
      hour: 'numeric',
      minute: '2-digit',
    });
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[500px] max-h-[90vh] sm:max-h-[85vh] p-0 flex flex-col overflow-hidden">
        <div className="px-6 pt-6">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Bell className="h-5 w-5 text-[var(--brand)]" />
              Set Event Reminder
            </DialogTitle>
            <DialogDescription>
              Choose when you'd like to be reminded about this event
            </DialogDescription>
          </DialogHeader>
        </div>

        <div className="space-y-4 px-6 py-4 overflow-y-auto flex-1">
          {/* Event Info */}
          <div className="rounded-lg border bg-muted/50 p-3">
            <p className="text-sm font-medium text-muted-foreground">Event</p>
            <p className="font-semibold">{eventTitle}</p>
            <p className="text-sm text-muted-foreground mt-1">
              {formatEventTime(eventStartTime)}
            </p>
          </div>

          {/* Reminder Time Selection */}
          <div className="space-y-3">
            <Label>Remind me</Label>
            <RadioGroup
              value={selectedMinutes.toString()}
              onValueChange={(value) => setSelectedMinutes(parseInt(value, 10))}
            >
              <div className="grid gap-3">
                {REMINDER_OPTIONS.map((option) => (
                  <div key={option.minutes} className="flex items-start space-x-3">
                    <RadioGroupItem
                      value={option.minutes.toString()}
                      id={`reminder-${option.minutes}`}
                      className="mt-1"
                    />
                    <Label
                      htmlFor={`reminder-${option.minutes}`}
                      className="flex-1 cursor-pointer"
                    >
                      <div className="flex items-center justify-between">
                        <div>
                          <p className="font-medium">{option.label}</p>
                          <p className="text-sm text-muted-foreground">
                            {option.description}
                          </p>
                        </div>
                        {selectedMinutes === option.minutes && (
                          <CheckCircle2 className="h-5 w-5 text-[var(--brand)]" />
                        )}
                      </div>
                    </Label>
                  </div>
                ))}
              </div>
            </RadioGroup>
          </div>

          {/* Reminder Preview */}
          <div className="rounded-lg border bg-blue-50 dark:bg-blue-950/20 p-4 space-y-2">
            <p className="text-sm font-medium">Reminder Preview</p>
            <p className="text-sm text-muted-foreground">
              You'll be reminded on{' '}
              <span className="font-semibold text-foreground">
                {calculateReminderTime(selectedMinutes)}
              </span>
              {' '}({formatReminderTime(selectedMinutes)} before the event)
            </p>
          </div>

          {/* Reminder Format Info */}
          <div className="rounded-lg border bg-muted/30 p-4 space-y-3">
            <p className="text-sm font-medium">How you'll be notified:</p>
            <div className="space-y-2">
              <div className="flex items-start gap-3">
                <Smartphone className="h-5 w-5 text-[var(--brand)] mt-0.5 flex-shrink-0" />
                <div className="flex-1">
                  <p className="text-sm font-medium">Browser Notification</p>
                  <p className="text-xs text-muted-foreground">
                    A notification will appear on your device when the reminder time is reached
                  </p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <Mail className="h-5 w-5 text-[var(--brand)] mt-0.5 flex-shrink-0" />
                <div className="flex-1">
                  <p className="text-sm font-medium">Email Notification</p>
                  <p className="text-xs text-muted-foreground">
                    An email will be sent to your registered email address (if configured)
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>

        <DialogFooter className="mt-auto sticky bottom-0 bg-background/95 backdrop-blur px-6 py-4 border-t">
          <div className="flex w-full justify-end gap-2">
            <Button
              variant="outline"
              onClick={() => onOpenChange(false)}
              disabled={isLoading}
            >
              Cancel
            </Button>
            <Button onClick={handleConfirm} disabled={isLoading}>
              {isLoading
                ? 'Setting...'
                : currentReminderMinutes
                ? 'Update Reminder'
                : 'Set Reminder'}
            </Button>
          </div>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

