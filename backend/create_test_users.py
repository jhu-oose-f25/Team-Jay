#!/usr/bin/env python3
"""
Create test users for testing follow functionality
Creates multiple users with different interests and some sample data
"""

import requests
import json
import time
from uuid import UUID

BASE_URL = "http://localhost:8000"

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

def main():
    print_section("CREATE TEST USERS FOR FOLLOW TESTING")
    
    # Test users with different interests
    test_users = [
        {
            "username": "alice_music",
            "email": "alice@test.com",
            "interests": ["music", "social"]
        },
        {
            "username": "bob_arts",
            "email": "bob@test.com",
            "interests": ["arts", "social"]
        },
        {
            "username": "charlie_tech",
            "email": "charlie@test.com",
            "interests": ["tech", "music"]
        },
        {
            "username": "diana_outdoors",
            "email": "diana@test.com",
            "interests": ["outdoors", "social"]
        },
        {
            "username": "eve_volunteer",
            "email": "eve@test.com",
            "interests": ["volunteering", "social"]
        }
    ]
    
    profiles = {}
    
    for user in test_users:
        profile_id = create_test_user(
            user["username"],
            user["email"],
            user["interests"]
        )
        if profile_id:
            profiles[user["username"]] = profile_id
    
    print_section("TEST USERS CREATED")
    print("\nProfile IDs:")
    for username, profile_id in profiles.items():
        print(f"  {username:20} -> {profile_id}")
    
    print("\n" + "=" * 60)
    print("  NEXT STEPS")
    print("=" * 60)
    print("\n1. Test following relationships:")
    print("   Use the follow endpoints to make users follow each other")
    print("\n2. Add sample data:")
    print("   - Bookmark some events for each user")
    print("   - Mark some events as 'interested' or 'attending'")
    print("   - Add feedback/ratings to events")
    print("\n3. Test viewing followed users' activity:")
    print("   Use the new endpoints to see what followed users are doing")
    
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
        
        print("\n✅ Test users created successfully!")
        print(f"\nCreated {len(profiles)} test users")
        
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to backend")
        print(f"   Make sure the backend is running at {BASE_URL}")
        exit(1)
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
