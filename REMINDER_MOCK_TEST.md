# Reminder Mock Test Guide

This guide explains how to test the reminder functionality using mock data and test scripts.

## Quick Test Script

We've created a Python script to help test reminders without waiting for actual event times.

### Prerequisites

1. Backend server running on `http://localhost:8000`
2. Python 3 with `requests` library installed
3. A valid profile ID (from your logged-in user)

### Installation

```bash
# Install requests if not already installed
pip3 install requests
```

### Usage

#### 1. Get Your Profile ID

First, get your profile ID from the browser console:

```javascript
// In browser console (F12)
const profileId = localStorage.getItem('profile_id');
console.log('Your Profile ID:', profileId);
```

Or check the Network tab when loading the app - look for API calls with your profile ID.

#### 2. List Existing Reminders

```bash
cd events-app
python3 test_reminder_mock.py --profile-id YOUR_PROFILE_ID --action list
```

#### 3. Create a Test Reminder

Create a reminder that will trigger in 1 minute (for quick testing):

```bash
python3 test_reminder_mock.py \
  --profile-id YOUR_PROFILE_ID \
  --action create \
  --reminder-minutes 1
```

The script will automatically find an upcoming event, or you can specify one:

```bash
python3 test_reminder_mock.py \
  --profile-id YOUR_PROFILE_ID \
  --action create \
  --event-id EVENT_ID \
  --reminder-minutes 1
```

#### 4. Manually Trigger a Reminder

To test notifications immediately without waiting:

```bash
python3 test_reminder_mock.py \
  --profile-id YOUR_PROFILE_ID \
  --action trigger \
  --event-id EVENT_ID
```

This will:
- Send browser notification (if frontend is running)
- Show browser alert
- Send email (if SMTP is configured)
- Mark reminder as notified

## Testing Workflow

### Option 1: Quick Test (Manual Trigger)

1. **Create a reminder** for any event:
   ```bash
   python3 test_reminder_mock.py --profile-id YOUR_ID --action create
   ```

2. **Get the event ID** from the output or list reminders:
   ```bash
   python3 test_reminder_mock.py --profile-id YOUR_ID --action list
   ```

3. **Manually trigger** the reminder:
   ```bash
   python3 test_reminder_mock.py --profile-id YOUR_ID --action trigger --event-id EVENT_ID
   ```

4. **Check your browser** - you should see:
   - Browser notification popup
   - Alert dialog
   - Email (if configured)

### Option 2: Time-Based Test

1. **Create a reminder** with 1 minute before event:
   ```bash
   python3 test_reminder_mock.py --profile-id YOUR_ID --action create --reminder-minutes 1
   ```

2. **Wait 1 minute** - the frontend reminder service will automatically check and trigger

3. **Check notifications** in your browser

### Option 3: Database Direct Test

You can also modify reminder times directly in the database:

```sql
-- Connect to your database
-- Set reminder to 1 minute before (for testing)
UPDATE app.reminders 
SET reminder_minutes = 1,
    notified = false
WHERE profile_id = 'YOUR_PROFILE_ID'::uuid
AND event_id = 'EVENT_ID'::uuid;
```

Then wait 1 minute for the frontend service to check.

## Testing Email

To test email notifications:

1. **Configure SMTP** in `backend/.env` (see `REMINDER_EMAIL_SETUP.md`)

2. **Trigger a reminder**:
   ```bash
   python3 test_reminder_mock.py --profile-id YOUR_ID --action trigger --event-id EVENT_ID
   ```

3. **Check your email inbox** for the reminder email

## Testing Browser Notifications

1. **Grant notification permission** in your browser:
   - The app will request permission on first load
   - Or manually: `Notification.requestPermission()` in console

2. **Create and trigger a reminder** (see above)

3. **Check for notifications**:
   - Browser notification should appear
   - Alert dialog should show
   - Check browser console for any errors

## Troubleshooting

### Script Returns 404

- Ensure backend is running: `curl http://localhost:8000/healthz`
- Check that the endpoint exists: `curl http://localhost:8000/events/batch?event_ids=test`

### No Notifications Appear

- Check browser notification permission
- Check browser console for errors
- Verify reminder service is running (check `profile-context.tsx`)

### Email Not Sending

- Check SMTP configuration in `backend/.env`
- Check backend logs: `tail -f /tmp/backend.log`
- Verify email address in profile: Check database or API

### Reminder Not Triggering

- Check reminder time: `python3 test_reminder_mock.py --profile-id YOUR_ID --action list`
- Verify event start time is in the future
- Check frontend reminder service is running (should check every minute)

## Example Session

```bash
# 1. Get your profile ID (from browser console)
PROFILE_ID="98ddc6ba-8c58-48f0-b7ed-6ce3f22d60de"

# 2. List existing reminders
python3 test_reminder_mock.py --profile-id $PROFILE_ID --action list

# 3. Create a test reminder
python3 test_reminder_mock.py --profile-id $PROFILE_ID --action create --reminder-minutes 1

# 4. List again to see the new reminder
python3 test_reminder_mock.py --profile-id $PROFILE_ID --action list

# 5. Get event ID from output, then trigger manually
EVENT_ID="306d7cca-3df7-4d67-b9b3-22c5690ecb2d"
python3 test_reminder_mock.py --profile-id $PROFILE_ID --action trigger --event-id $EVENT_ID
```

## Notes

- Reminders are checked every minute by the frontend service
- Each reminder is only sent once (marked as `notified = true`)
- Browser notifications require user permission
- Email requires SMTP configuration
- Test reminders use real event data from the database

