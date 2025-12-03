#!/bin/bash

echo "🔍 Reminder Feature Diagnostic Tool"
echo "===================================="
echo ""

# Check backend
echo "1. Checking backend server..."
if curl -s http://127.0.0.1:8000/healthz > /dev/null; then
    echo "   ✅ Backend is running"
    HEALTH=$(curl -s http://127.0.0.1:8000/healthz)
    echo "   Response: $HEALTH"
else
    echo "   ❌ Backend is not running"
    exit 1
fi

echo ""
echo "2. Testing /events/batch endpoint..."
TEST_EVENT_ID="90e26497-5ee9-45cd-bdde-b519affd376f"
RESPONSE=$(curl -s -w "\nHTTP_CODE:%{http_code}" "http://127.0.0.1:8000/events/batch?event_ids=$TEST_EVENT_ID")
HTTP_CODE=$(echo "$RESPONSE" | grep "HTTP_CODE" | cut -d: -f2)
BODY=$(echo "$RESPONSE" | grep -v "HTTP_CODE")

if [ "$HTTP_CODE" = "200" ]; then
    echo "   ✅ Endpoint returns 200 OK"
    EVENT_COUNT=$(echo "$BODY" | python3 -c "import sys, json; data=json.load(sys.stdin); print(len(data))" 2>/dev/null || echo "0")
    echo "   Found $EVENT_COUNT event(s)"
else
    echo "   ❌ Endpoint returns $HTTP_CODE"
    echo "   Response: $BODY"
fi

echo ""
echo "3. Checking backend logs for errors..."
ERRORS=$(tail -100 /tmp/backend.log 2>/dev/null | grep -i "error\|exception" | tail -5)
if [ -z "$ERRORS" ]; then
    echo "   ✅ No recent errors in logs"
else
    echo "   ⚠️  Recent errors found:"
    echo "$ERRORS" | sed 's/^/      /'
fi

echo ""
echo "4. Testing reminder endpoints..."
PROFILE_ID="98ddc6ba-8c58-48f0-b7ed-6ce3f22d60de"
REMINDERS=$(curl -s "http://127.0.0.1:8000/profiles/$PROFILE_ID/reminders")
if echo "$REMINDERS" | grep -q "event_id"; then
    REMINDER_COUNT=$(echo "$REMINDERS" | python3 -c "import sys, json; data=json.load(sys.stdin); print(len(data))" 2>/dev/null || echo "0")
    echo "   ✅ Found $REMINDER_COUNT reminder(s)"
else
    echo "   ⚠️  No reminders found or error occurred"
    echo "   Response: $REMINDERS"
fi

echo ""
echo "5. Frontend check..."
if ps aux | grep -E "next|node.*3000" | grep -v grep > /dev/null; then
    echo "   ✅ Frontend server is running"
else
    echo "   ⚠️  Frontend server may not be running"
fi

echo ""
echo "===================================="
echo "Diagnostic complete!"
echo ""
echo "Next steps:"
echo "1. Open browser console (F12)"
echo "2. Check for errors related to 'fetchEventsByIds' or 'events/batch'"
echo "3. Try manually calling the API from console:"
echo "   fetch('http://localhost:8000/events/batch?event_ids=90e26497-5ee9-45cd-bdde-b519affd376f')"
echo "4. Check Network tab for failed requests"

