# Reminder Email Setup Guide

This guide explains how to configure email notifications for event reminders.

## Features

The reminder system now supports:
1. **Browser Notifications** - Native browser notifications when reminder time is reached
2. **Browser Alerts** - Alert popup when reminder time is reached
3. **Email Notifications** - Email sent to user's registered email address

## Email Configuration

To enable email notifications, you need to configure SMTP settings in your backend environment.

### Environment Variables

Add these to your `.env` file in the `events-app/backend/` directory:

```bash
# SMTP Configuration
SMTP_HOST=smtp.gmail.com          # SMTP server hostname
SMTP_PORT=587                      # SMTP port (587 for TLS, 465 for SSL)
SMTP_USER=your-email@gmail.com     # Your email address
SMTP_PASSWORD=your-app-password    # Your email password or app password
SMTP_FROM=your-email@gmail.com     # From address (defaults to SMTP_USER)
```

### Gmail Setup

If using Gmail:

1. **Enable 2-Factor Authentication** on your Google account
2. **Generate an App Password**:
   - Go to Google Account settings
   - Security → 2-Step Verification → App passwords
   - Generate a password for "Mail"
   - Use this password as `SMTP_PASSWORD`

3. **Configuration**:
   ```bash
   SMTP_HOST=smtp.gmail.com
   SMTP_PORT=587
   SMTP_USER=your-email@gmail.com
   SMTP_PASSWORD=your-16-char-app-password
   SMTP_FROM=your-email@gmail.com
   ```

### Other Email Providers

#### Outlook/Hotmail
```bash
SMTP_HOST=smtp-mail.outlook.com
SMTP_PORT=587
SMTP_USER=your-email@outlook.com
SMTP_PASSWORD=your-password
```

#### SendGrid
```bash
SMTP_HOST=smtp.sendgrid.net
SMTP_PORT=587
SMTP_USER=apikey
SMTP_PASSWORD=your-sendgrid-api-key
SMTP_FROM=your-verified-sender@example.com
```

#### Custom SMTP
```bash
SMTP_HOST=your-smtp-server.com
SMTP_PORT=587
SMTP_USER=your-username
SMTP_PASSWORD=your-password
SMTP_FROM=noreply@yourdomain.com
```

## How It Works

1. **User sets a reminder** - User clicks the bell icon on an event card
2. **Reminder is stored** - Reminder saved in database with event ID and reminder time
3. **Frontend checks reminders** - Every minute, frontend checks if any reminders are due
4. **When reminder time arrives**:
   - Browser notification is sent
   - Browser alert is shown
   - Backend is called to send email and mark reminder as notified

## Testing

### Test Browser Notifications

1. Set a reminder for an event starting soon
2. Wait for the reminder time (or modify reminder time in database for testing)
3. You should see:
   - Browser notification popup
   - Alert dialog

### Test Email Notifications

1. Ensure SMTP is configured in `.env`
2. Set a reminder for an event
3. Wait for reminder time (or manually trigger by calling the notify endpoint)
4. Check your email inbox

### Manual Email Test

You can manually trigger an email by calling the API:

```bash
curl -X POST http://localhost:8000/profiles/{profile_id}/reminders/{event_id}/notify
```

## Troubleshooting

### Email Not Sending

1. **Check SMTP configuration** - Verify all environment variables are set correctly
2. **Check logs** - Backend logs will show email sending errors
3. **Test SMTP connection** - Use a tool like `telnet` or Python's `smtplib` to test
4. **Check firewall** - Ensure port 587 or 465 is not blocked

### Browser Notifications Not Showing

1. **Check permissions** - Browser must have notification permission granted
2. **Check browser support** - Some browsers don't support notifications
3. **Check console** - Look for errors in browser console

### Reminders Not Triggering

1. **Check reminder service** - Ensure `startReminderService` is called when user logs in
2. **Check reminder times** - Verify reminder times are set correctly
3. **Check console** - Look for errors in browser console

## Notes

- If SMTP is not configured, the system will still work but emails won't be sent
- Browser notifications and alerts will always work (if permission is granted)
- Reminders are checked every minute
- Each reminder is only sent once (marked as `notified = true` after sending)

