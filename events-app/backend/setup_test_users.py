#!/usr/bin/env python3
"""
Comprehensive test setup for follow functionality
Creates test users, sets up following relationships, and adds sample data
"""

import requests
import json
import time
from uuid import UUID

BASE_URL = "http://localhost:8000"
TIMESTAMP = int(time.time())

def print_section(title: str):
    """Print a formatted section header"""
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)

def create_test_user(username: str, email: str, interests: list):
    """Create a test user with interests"""
    print(f"\nCreating user: {username} ({email})")
    
    # Create profile
    response = requests.post(
        f"{BASE_URL}/profiles",
        json={
            "username": username,
            "email": email
        }
    )
    
    if response.status_code != 201:
        print(f"  ✗ Failed to create profile: {response.status_code}")
        print(f"  Error: {response.text}")
        return None
    
    profile = response.json()
    profile_id = profile["id"]
    print(f"  ✓ Created profile: {profile_id}")
    
    # Set interests
    if interests:
        interest_items = [{"slug": slug, "weight": 0.8} for slug in interests]
        response = requests.put(
            f"{BASE_URL}/profiles/{profile_id}/interests",
            json={"items": interest_items}
        )
        
        if response.status_code == 200:
            print(f"  ✓ Set interests: {', '.join(interests)}")
        else:
            print(f"  ⚠ Failed to set interests: {response.status_code}")
    
    return profile_id

def get_events(limit=10):
    """Get some events to use for testing"""
    response = requests.get(f"{BASE_URL}/events?page_size={limit}")
    if response.status_code == 200:
        data = response.json()
        return [event["id"] for event in data.get("items", [])]
    return []

def setup_following(profiles: dict):
    """Set up following relationships"""
    print_section("SETTING UP FOLLOWING RELATIONSHIPS")
    
    # Get profile IDs by username pattern
    alice_id = next((pid for uname, pid in profiles.items() if 'alice' in uname), None)
    bob_id = next((pid for uname, pid in profiles.items() if 'bob' in uname), None)
    charlie_id = next((pid for uname, pid in profiles.items() if 'charlie' in uname), None)
    diana_id = next((pid for uname, pid in profiles.items() if 'diana' in uname), None)
    
    # Alice follows Bob and Charlie
    if alice_id and bob_id:
        response = requests.post(
            f"{BASE_URL}/profiles/{alice_id}/follow/{bob_id}"
        )
        if response.status_code == 200:
            print("  ✓ Alice follows Bob")
        else:
            print(f"  ✗ Failed: {response.status_code}")
    
    if alice_id and charlie_id:
        response = requests.post(
            f"{BASE_URL}/profiles/{alice_id}/follow/{charlie_id}"
        )
        if response.status_code == 200:
            print("  ✓ Alice follows Charlie")
        else:
            print(f"  ✗ Failed: {response.status_code}")
    
    # Bob follows Charlie and Diana
    if bob_id and charlie_id:
        response = requests.post(
            f"{BASE_URL}/profiles/{bob_id}/follow/{charlie_id}"
        )
        if response.status_code == 200:
            print("  ✓ Bob follows Charlie")
        else:
            print(f"  ✗ Failed: {response.status_code}")
    
    if bob_id and diana_id:
        response = requests.post(
            f"{BASE_URL}/profiles/{bob_id}/follow/{diana_id}"
        )
        if response.status_code == 200:
            print("  ✓ Bob follows Diana")
        else:
            print(f"  ✗ Failed: {response.status_code}")

def add_sample_data(profiles: dict, events: list):
    """Add bookmarks, attendance, and feedback for test users"""
    print_section("ADDING SAMPLE DATA")
    
    if not events:
        print("  ⚠ No events available to add sample data")
        return
    
    # Get profile IDs by username pattern
    alice_id = next((pid for uname, pid in profiles.items() if 'alice' in uname), None)
    bob_id = next((pid for uname, pid in profiles.items() if 'bob' in uname), None)
    charlie_id = next((pid for uname, pid in profiles.items() if 'charlie' in uname), None)
    diana_id = next((pid for uname, pid in profiles.items() if 'diana' in uname), None)
    
    # Alice bookmarks some events
    if alice_id and len(events) > 0:
        for event_id in events[:2]:
            response = requests.post(
                f"{BASE_URL}/profiles/{alice_id}/bookmarks/{event_id}"
            )
            if response.status_code == 200:
                print(f"  ✓ Alice bookmarked event {event_id[:8]}...")
    
    # Bob marks events as interested
    if bob_id and len(events) > 1:
        for event_id in events[1:3]:
            response = requests.post(
                f"{BASE_URL}/profiles/{bob_id}/attendance/{event_id}?status=interested"
            )
            if response.status_code == 200:
                print(f"  ✓ Bob marked event {event_id[:8]}... as interested")
    
    # Charlie marks events as attending
    if charlie_id and len(events) > 2:
        for event_id in events[2:4]:
            response = requests.post(
                f"{BASE_URL}/profiles/{charlie_id}/attendance/{event_id}?status=attending"
            )
            if response.status_code == 200:
                print(f"  ✓ Charlie marked event {event_id[:8]}... as attending")
    
    # Diana bookmarks and marks as interested
    if diana_id and len(events) > 3:
        response = requests.post(
            f"{BASE_URL}/profiles/{diana_id}/bookmarks/{events[3]}"
        )
        if response.status_code == 200:
            print(f"  ✓ Diana bookmarked event {events[3][:8]}...")
        
        response = requests.post(
            f"{BASE_URL}/profiles/{diana_id}/attendance/{events[3]}?status=interested"
        )
        if response.status_code == 200:
            print(f"  ✓ Diana marked event {events[3][:8]}... as interested")

def test_viewing_activity(profiles: dict):
    """Test viewing followed users' activity"""
    print_section("TESTING VIEWING FOLLOWED USERS' ACTIVITY")
    
    alice_id = next((pid for uname, pid in profiles.items() if 'alice' in uname), None)
    if not alice_id:
        print("  ⚠ Alice profile not found")
        return
    
    # Alice views activity from users she follows
    response = requests.get(
        f"{BASE_URL}/profiles/{alice_id}/following/activity?limit=20"
    )
    
    if response.status_code == 200:
        data = response.json()
        print(f"  ✓ Found {data['total']} activities from followed users")
        print(f"\n  Activities:")
        for activity in data['activities'][:5]:  # Show first 5
            print(f"    - {activity.get('username', 'Unknown')}: {activity.get('activity_type', 'unknown')} - {activity.get('title', 'Unknown event')[:50]}")
    else:
        print(f"  ✗ Failed to get activity: {response.status_code}")
        print(f"  Error: {response.text}")

def main():
    print_section("COMPREHENSIVE TEST USER SETUP")
    
    # Test users with different interests (using timestamp for unique emails)
    test_users = [
        {
            "username": f"alice_music_{TIMESTAMP}",
            "email": f"alice_{TIMESTAMP}@test.com",
            "interests": ["music", "social"]
        },
        {
            "username": f"bob_arts_{TIMESTAMP}",
            "email": f"bob_{TIMESTAMP}@test.com",
            "interests": ["arts", "social"]
        },
        {
            "username": f"charlie_tech_{TIMESTAMP}",
            "email": f"charlie_{TIMESTAMP}@test.com",
            "interests": ["tech", "music"]
        },
        {
            "username": f"diana_outdoors_{TIMESTAMP}",
            "email": f"diana_{TIMESTAMP}@test.com",
            "interests": ["outdoors", "social"]
        },
        {
            "username": f"eve_volunteer_{TIMESTAMP}",
            "email": f"eve_{TIMESTAMP}@test.com",
            "interests": ["volunteering", "social"]
        }
    ]
    
    profiles = {}
    
    # Step 1: Create test users
    print_section("STEP 1: CREATE TEST USERS")
    for user in test_users:
        profile_id = create_test_user(
            user["username"],
            user["email"],
            user["interests"]
        )
        if profile_id:
            profiles[user["username"]] = profile_id
    
    if not profiles:
        print("\n❌ Failed to create any test users")
        return
    
    # Step 2: Get some events
    print_section("STEP 2: GET EVENTS FOR TESTING")
    events = get_events(limit=10)
    print(f"  ✓ Found {len(events)} events")
    
    # Step 3: Set up following relationships
    setup_following(profiles)
    
    # Step 4: Add sample data
    add_sample_data(profiles, events)
    
    # Step 5: Test viewing activity
    test_viewing_activity(profiles)
    
    print_section("SETUP COMPLETE")
    print("\n✅ Test users created and configured!")
    print(f"\nProfile IDs:")
    for username, profile_id in profiles.items():
        print(f"  {username:20} -> {profile_id}")
    
    print("\n" + "=" * 60)
    print("  TESTING GUIDE")
    print("=" * 60)
    alice_id = next((pid for uname, pid in profiles.items() if 'alice' in uname), None) or 'PROFILE_ID'
    print("\n1. View a user's activity:")
    print(f"   GET /profiles/{alice_id}/activity")
    print("\n2. View followed users' activity:")
    print(f"   GET /profiles/{alice_id}/following/activity")
    print("\n3. Test following relationships:")
    print("   Use the follow endpoints to make users follow each other")
    print("\n4. Add more data:")
    print("   - Bookmark events: POST /profiles/{id}/bookmarks/{event_id}")
    print("   - Set attendance: POST /profiles/{id}/attendance/{event_id}?status=interested|attending|attended")
    
    return profiles

if __name__ == "__main__":
    try:
        # Check if backend is running
        response = requests.get(f"{BASE_URL}/healthz")
        if response.status_code != 200:
            print("❌ Backend is not running or not healthy")
            print(f"   Status: {response.status_code}")
            exit(1)
        
        print("✓ Backend is running")
        
        profiles = main()
        
        if profiles:
            print("\n✅ Setup completed successfully!")
        else:
            print("\n❌ Setup failed")
            exit(1)
            
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to backend")
        print(f"   Make sure the backend is running at {BASE_URL}")
        exit(1)
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        exit(1)

