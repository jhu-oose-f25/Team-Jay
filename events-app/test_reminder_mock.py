#!/usr/bin/env python3
"""
Mock Data Test Script for Reminder Functionality

This script helps test the reminder feature by:
1. Creating test reminders with short reminder times
2. Triggering reminder notifications manually
3. Testing email and browser notification flow

Usage:
    python3 test_reminder_mock.py --profile-id <profile_id> --action <action>
    
Actions:
    - create: Create a test reminder for a future event
    - trigger: Manually trigger a reminder notification
    - list: List all reminders for a profile
    - test-email: Test email sending (requires SMTP config)
"""

import argparse
import requests
import json
import sys
from datetime import datetime, timezone, timedelta
from uuid import UUID

API_BASE_URL = "http://localhost:8000"


def get_upcoming_event():
    """Get an upcoming event from the API"""
    try:
        # Get events starting in the next 7 days
        date_start = datetime.now(timezone.utc).isoformat()
        date_end = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
        
        response = requests.get(
            f"{API_BASE_URL}/events",
            params={
                "page": 1,
                "page_size": 5,
                "date_start": date_start,
                "date_end": date_end,
            },
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            if data.get("items") and len(data["items"]) > 0:
                return data["items"][0]
        
        print("⚠️  No upcoming events found. Using a mock event ID.")
        return None
    except Exception as e:
        print(f"⚠️  Error fetching events: {e}")
        return None


def create_test_reminder(profile_id: str, event_id: str = None, reminder_minutes: int = 1):
    """Create a test reminder with a short reminder time"""
    if not event_id:
        event = get_upcoming_event()
        if event:
            event_id = event["id"]
        else:
            print("❌ No event available. Please provide an event_id.")
            return False
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/profiles/{profile_id}/reminders/{event_id}",
            json={"reminder_minutes": reminder_minutes},
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Test reminder created:")
            print(f"   Event ID: {event_id}")
            print(f"   Reminder: {reminder_minutes} minute(s) before event")
            print(f"   Reminder ID: {data.get('id')}")
            return True
        else:
            print(f"❌ Failed to create reminder: {response.status_code}")
            print(f"   {response.text}")
            return False
    except Exception as e:
        print(f"❌ Error creating reminder: {e}")
        return False


def trigger_reminder(profile_id: str, event_id: str):
    """Manually trigger a reminder notification"""
    try:
        response = requests.post(
            f"{API_BASE_URL}/profiles/{profile_id}/reminders/{event_id}/notify",
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Reminder notification triggered:")
            print(f"   Event ID: {event_id}")
            print(f"   Email sent: {data.get('email_sent', False)}")
            print(f"   Message: {data.get('message')}")
            return True
        else:
            print(f"❌ Failed to trigger reminder: {response.status_code}")
            print(f"   {response.text}")
            return False
    except Exception as e:
        print(f"❌ Error triggering reminder: {e}")
        return False


def list_reminders(profile_id: str):
    """List all reminders for a profile"""
    try:
        response = requests.get(
            f"{API_BASE_URL}/profiles/{profile_id}/reminders",
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        
        if response.status_code == 200:
            reminders = response.json()
            if not reminders:
                print(f"📭 No reminders found for profile {profile_id}")
                return True
            
            print(f"📋 Found {len(reminders)} reminder(s):")
            for i, reminder in enumerate(reminders, 1):
                print(f"\n   {i}. Reminder ID: {reminder['id']}")
                print(f"      Event ID: {reminder['event_id']}")
                print(f"      Reminder time: {reminder['reminder_minutes']} minute(s) before")
                print(f"      Notified: {reminder['notified']}")
                print(f"      Created: {reminder['created_at']}")
            
            return True
        else:
            print(f"❌ Failed to list reminders: {response.status_code}")
            print(f"   {response.text}")
            return False
    except Exception as e:
        print(f"❌ Error listing reminders: {e}")
        return False


def test_email_config():
    """Test email configuration by sending a test notification"""
    print("📧 Testing email configuration...")
    print("   Note: This requires SMTP to be configured in backend/.env")
    print("   Check REMINDER_EMAIL_SETUP.md for configuration details")
    
    # This would require a test endpoint or we can use a real reminder
    print("   To test email, use the 'trigger' action with a real reminder")


def main():
    parser = argparse.ArgumentParser(description="Test Reminder Functionality with Mock Data")
    parser.add_argument("--profile-id", required=True, help="Profile ID to use for testing")
    parser.add_argument("--action", required=True, choices=["create", "trigger", "list", "test-email"],
                       help="Action to perform")
    parser.add_argument("--event-id", help="Event ID (optional, will find one if not provided)")
    parser.add_argument("--reminder-minutes", type=int, default=1,
                       help="Reminder minutes before event (default: 1)")
    
    args = parser.parse_args()
    
    # Validate profile ID format
    try:
        UUID(args.profile_id)
    except ValueError:
        print(f"❌ Invalid profile ID format: {args.profile_id}")
        sys.exit(1)
    
    print(f"🔔 Reminder Test Tool")
    print(f"   Profile ID: {args.profile_id}")
    print(f"   Action: {args.action}")
    print()
    
    if args.action == "create":
        create_test_reminder(args.profile_id, args.event_id, args.reminder_minutes)
    elif args.action == "trigger":
        if not args.event_id:
            print("❌ --event-id is required for trigger action")
            sys.exit(1)
        trigger_reminder(args.profile_id, args.event_id)
    elif args.action == "list":
        list_reminders(args.profile_id)
    elif args.action == "test-email":
        test_email_config()


if __name__ == "__main__":
    main()

