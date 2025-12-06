# Event Reminder Testing Guide

This guide will help you test the event reminder/alert feature.

## Prerequisites

1. **Run the Database Migration**
   ```bash
   cd events-app/backend
   python run_migration.py migrations/018_add_reminders.sql
   ```

2. **Ensure Backend and Frontend are Running**
   - Backend: `http://localhost:8000`
   - Frontend: `http://localhost:3000`

## Testing Steps

### 1. Test Reminder UI (Setting Reminders)

1. **Login to the app**
   - Go to `http://localhost:3000`
   - Login with your account

2. **Find an upcoming event**
   - Browse events in the feed
   - Look for an event that starts in the future (at least 1 hour away)

3. **Set a reminder**
   - Click the **bell icon** (🔔) on an event card
   - The bell should fill in and change color to indicate it's active
   - Tooltip should show "Remove reminder (1 hour before event)"

4. **Verify reminder is saved**
   - Refresh the page
   - The bell icon should still be filled/active
   - This confirms the reminder was saved to the database

5. **Remove a reminder**
   - Click the bell icon again
   - The bell should become unfilled
   - Tooltip should show "Set reminder (1 hour before event)"

### 2. Test Browser Notifications

#### Step 1: Grant Notification Permission

1. **Open browser console** (F12 or Cmd+Option+I)
2. **Check notification permission status**
   ```javascript
   Notification.permission
   ```
   - Should show: `"default"`, `"granted"`, or `"denied"`

3. **If permission is "default":**
   - The app will automatically request permission when you log in
   - Or manually request:
   ```javascript
   Notification.requestPermission().then(permission => console.log(permission))
   ```

4. **Grant permission** when the browser prompts you

#### Step 2: Test Notification Display

1. **Manually trigger a notification** (for testing):
   ```javascript
   // In browser console
   new Notification("Test Reminder", {
     body: "This is a test notification",
     icon: "/favicon.ico"
   })
   ```
   - You should see a browser notification appear

#### Step 3: Test Reminder Service (Quick Test)

Since reminders are set for 1 hour before events, you can test the service by:

1. **Create a test reminder for an event starting soon**
   - Find an event starting in 5-10 minutes
   - Set a reminder with 1 minute before (you'll need to modify the code temporarily)

2. **Or modify the reminder time in the database:**
   ```sql
   -- Connect to your database and run:
   UPDATE app.reminders 
   SET reminder_minutes = 1 
   WHERE profile_id = 'YOUR_PROFILE_ID' 
   AND event_id = 'EVENT_ID_STARTING_SOON';
   ```

3. **Wait 1 minute** - the notification should appear automatically

### 3. Test Reminder Service (Automated Check)

The reminder service checks every minute. To verify it's working:

1. **Open browser console**
2. **Check if service is running:**
   ```javascript
   // The service should be running automatically when logged in
   // Check console for any errors
   ```

3. **Monitor console logs:**
   - Look for: `"Error checking reminders:"` (if there are issues)
   - No errors means the service is running

### 4. Test with Different Reminder Times

Currently, reminders are set to 1 hour (60 minutes) before events. To test different times:

#### Option A: Modify Frontend Code (Temporary)

In `event-card.tsx`, change the default reminder time:
```typescript
// Line ~250, change from:
await addReminder(profileId, event.id, 60);
// To:
await addReminder(profileId, event.id, 1); // 1 minute before (for testing)
```

#### Option B: Use Database Directly

```sql
-- Set reminder to 1 minute before for testing
UPDATE app.reminders 
SET reminder_minutes = 1,
    notified = false
WHERE profile_id = 'YOUR_PROFILE_ID';
```

### 5. Verify Reminder Data

Check that reminders are stored correctly:

1. **Via API:**
   ```bash
   curl http://localhost:8000/profiles/YOUR_PROFILE_ID/reminders
   ```

2. **Via Database:**
   ```sql
   SELECT * FROM app.reminders WHERE profile_id = 'YOUR_PROFILE_ID';
   ```

### 6. Test Edge Cases

1. **Past Events:**
   - Try to set a reminder for an event that already happened
   - Should show an error or prevent setting

2. **Multiple Reminders:**
   - Set reminders for multiple events
   - All should work independently

3. **Notification Permission Denied:**
   - Deny notification permission
   - Reminders should still save, but notifications won't show
   - Check console for warnings

4. **Browser Not Supported:**
   - Test in different browsers
   - Some older browsers may not support notifications

## Troubleshooting

### Reminders Not Saving

1. **Check backend logs:**
   ```bash
   tail -f /tmp/backend.log
   ```

2. **Check browser console** for API errors

3. **Verify migration ran:**
   ```sql
   SELECT * FROM information_schema.tables 
   WHERE table_schema = 'app' AND table_name = 'reminders';
   ```

### Notifications Not Appearing

1. **Check permission:**
   ```javascript
   Notification.permission
   ```
   - Must be `"granted"`

2. **Check browser settings:**
   - Chrome: Settings → Privacy → Site Settings → Notifications
   - Firefox: Preferences → Privacy → Permissions → Notifications

3. **Check if service is running:**
   - Look for errors in console
   - Verify `startReminderService` is called in ProfileProvider

4. **Check reminder timing:**
   - Reminder must be within 1 minute window
   - Event must be in the future

### Service Not Starting

1. **Check ProfileProvider:**
   - Ensure `profileId` is set
   - Check console for errors

2. **Check imports:**
   - Verify `notifications.ts` is imported correctly

## Quick Test Script

Run this in browser console to test the full flow:

```javascript
// 1. Check permission
console.log('Permission:', Notification.permission);

// 2. Request permission if needed
if (Notification.permission === 'default') {
  Notification.requestPermission().then(p => console.log('New permission:', p));
}

// 3. Test notification
if (Notification.permission === 'granted') {
  new Notification('Test Event Reminder', {
    body: 'This is a test reminder notification',
    icon: '/favicon.ico',
    tag: 'test-reminder'
  });
}

// 4. Check reminders (if you have profileId)
// Replace YOUR_PROFILE_ID
fetch('http://localhost:8000/profiles/YOUR_PROFILE_ID/reminders')
  .then(r => r.json())
  .then(data => console.log('Your reminders:', data));
```

## Expected Behavior

✅ **Working correctly when:**
- Bell icon toggles on/off
- Reminder persists after page refresh
- Browser notification appears at reminder time
- No console errors
- Reminders appear in API response

❌ **Issues to watch for:**
- Bell icon doesn't toggle
- Reminder doesn't persist
- No notification at reminder time
- Console errors
- API returns 404/500 errors

## Next Steps for Production

For production, consider:
1. **Backend job** to mark reminders as `notified` after sending
2. **Email reminders** as fallback
3. **Multiple reminder times** (15 min, 1 hour, 1 day before)
4. **Reminder preferences** in user settings
5. **Push notifications** via service workers

