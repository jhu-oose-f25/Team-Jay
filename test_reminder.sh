#!/bin/bash

# Quick Reminder Test Script
# This script helps test the reminder feature

echo "🔔 Testing Event Reminders Feature"
echo "=================================="
echo ""

# Check if backend is running
echo "1. Checking backend..."
if curl -s http://localhost:8000/healthz > /dev/null; then
    echo "   ✅ Backend is running"
else
    echo "   ❌ Backend is not running. Please start it first."
    exit 1
fi

echo ""
echo "2. Testing reminder endpoints..."
echo "   (You need to be logged in with a profile_id)"
echo ""

# Get profile ID from user or use a test one
read -p "Enter your profile ID (or press Enter to skip API test): " PROFILE_ID

if [ -z "$PROFILE_ID" ]; then
    echo "   Skipping API test. You can test in the browser instead."
else
    echo ""
    echo "   Testing GET /profiles/$PROFILE_ID/reminders"
    curl -s "http://localhost:8000/profiles/$PROFILE_ID/reminders" | python3 -m json.tool 2>/dev/null || echo "   (No reminders found or error - this is OK)"
    echo ""
fi

echo ""
echo "3. Browser Testing Steps:"
echo "   📍 Open: http://localhost:3000"
echo "   📍 Make sure you're logged in"
echo "   📍 Find an event card"
echo "   📍 Click the bell icon (🔔) in the bottom right"
echo "   📍 The bell should fill in and change color"
echo "   📍 Refresh the page - bell should still be active"
echo ""
echo "4. Test Notification Permission:"
echo "   📍 Open browser console (F12)"
echo "   📍 Run: Notification.permission"
echo "   📍 Should show: 'granted', 'default', or 'denied'"
echo ""
echo "5. Test Notification:"
echo "   📍 In console, run:"
echo "      new Notification('Test', {body: 'This is a test'})"
echo "   📍 You should see a browser notification"
echo ""
echo "✅ Test complete! Check the browser for the reminder UI."

