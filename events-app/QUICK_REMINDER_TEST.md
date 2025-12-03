# Quick Reminder Test Guide

## Step-by-Step Testing

### 1. **Open the App**
- Go to: http://localhost:3000
- Make sure you're logged in

### 2. **Find an Event**
- Browse the events feed
- Look for an event that starts in the future (at least 1 hour away is ideal)

### 3. **Set a Reminder**
- On any event card, look for the **bell icon** (🔔) in the bottom right
- Click the bell icon
- It should:
  - Fill in with color (indicating it's active)
  - Show tooltip: "Remove reminder (1 hour before event)"

### 4. **Verify Reminder is Saved**
- Refresh the page (F5 or Cmd+R)
- The bell icon should still be filled/active
- This confirms the reminder was saved to the database ✅

### 5. **Test Browser Notifications**

**A. Grant Permission:**
- When you log in, the browser should ask for notification permission
- Click "Allow" or "Grant"
- Or manually check in browser console:
  ```javascript
  Notification.permission
  ```
  Should show: `"granted"`

**B. Test Notification Manually:**
Open browser console (F12) and run:
```javascript
new Notification("Test Reminder", {
  body: "This is a test notification",
  icon: "/favicon.ico"
})
```
You should see a browser notification appear ✅

### 6. **Test Reminder Service (Quick Test)**

Since reminders are set for 1 hour before events, here's how to test quickly:

**Option A: Use Browser Console**
1. Find an event starting in 5-10 minutes
2. Get your profile ID from localStorage:
   ```javascript
   localStorage.getItem('profile_id')
   ```
3. Set reminder to 1 minute before:
   ```javascript
   // Replace YOUR_PROFILE_ID and EVENT_ID
   fetch('http://localhost:8000/profiles/YOUR_PROFILE_ID/reminders/EVENT_ID', {
     method: 'POST',
     headers: {'Content-Type': 'application/json'},
     body: JSON.stringify({reminder_minutes: 1})
   }).then(r => r.json()).then(console.log)
   ```
4. Wait 1 minute - notification should appear automatically ✅

**Option B: Check Service is Running**
- Open browser console
- Look for errors (should be none)
- Service checks every minute automatically
- If you see "Error checking reminders" - there's an issue

### 7. **Remove a Reminder**
- Click the bell icon again on an event
- The bell should become unfilled
- Tooltip should show: "Set reminder (1 hour before event)"
- Refresh page - bell should stay unfilled ✅

## Quick Verification Commands

### Check Your Reminders (Browser Console):
```javascript
// Get your profile ID
const profileId = localStorage.getItem('profile_id');
console.log('Profile ID:', profileId);

// Get all your reminders
fetch(`http://localhost:8000/profiles/${profileId}/reminders`)
  .then(r => r.json())
  .then(data => {
    console.log('Your reminders:', data);
    console.log('Total reminders:', data.length);
  });
```

### Check Notification Permission:
```javascript
console.log('Permission:', Notification.permission);
// Should be: "granted", "default", or "denied"
```

### Test Notification:
```javascript
if (Notification.permission === 'granted') {
  new Notification('Test Event Reminder', {
    body: 'This is a test reminder notification',
    icon: '/favicon.ico',
    tag: 'test-reminder'
  });
} else {
  console.log('Permission not granted. Current:', Notification.permission);
}
```

## Expected Results

✅ **Working correctly when:**
- Bell icon toggles on/off smoothly
- Reminder persists after page refresh
- No console errors
- Browser notification appears at reminder time
- Reminders show up in API response

❌ **Issues to watch for:**
- Bell icon doesn't toggle
- Reminder doesn't persist
- Console shows 404/500 errors
- No notification at reminder time
- "Failed to add reminder" errors

## Troubleshooting

### Reminder Not Saving?
1. Check browser console for errors
2. Check backend logs: `tail -f /tmp/backend.log`
3. Verify you're logged in (check localStorage for profile_id)

### Notifications Not Appearing?
1. Check permission: `Notification.permission` (must be "granted")
2. Check browser settings (Chrome: Settings → Privacy → Notifications)
3. Check console for errors
4. Verify reminder time has passed

### Service Not Running?
1. Check console for errors
2. Verify profileId exists: `localStorage.getItem('profile_id')`
3. Check that ProfileProvider is initialized

## Next: Test with Real Timing

Once basic functionality works:
1. Set a reminder for an event starting in 2 hours
2. Wait 1 hour and 59 minutes
3. Notification should appear at the 1-hour mark ✅

