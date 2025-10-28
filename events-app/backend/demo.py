"""
Demo script showing how to use the Profiles & Interests API
Run this after starting the server: python api.py
"""

import requests
import json

BASE_URL = "http://localhost:8000"

def print_section(title):
    print("\n" + "="*60)
    print(f"  {title}")
    print("="*60)

def print_response(response):
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")

def main():
    print_section("BALTIMORE EVENTS API - PROFILES & INTERESTS DEMO")
    
    # Step 1: Create a profile
    print_section("1. Create a new profile")
    print("POST /profiles")
    response = requests.post(
        f"{BASE_URL}/profiles",
        json={
            "username": "demo_user",
            "email": "demo@example.com"
        }
    )
    print_response(response)
    profile_id = response.json()["id"]
    print(f"\nCreated profile with ID: {profile_id}")
    
    # Step 2: Get available interests
    print_section("2. Get available interests")
    print("GET /interests")
    response = requests.get(f"{BASE_URL}/interests")
    print_response(response)
    interests = response.json()
    print(f"\nFound {len(interests)} available interests")
    print("\nAvailable interests:")
    for interest in interests[:5]:  # Show first 5
        print(f"  - {interest['name']} ({interest['slug']})")
    
    # Step 3: Set user preferences
    print_section("3. Set user's interest preferences")
    print(f"PUT /profiles/{profile_id}/interests")
    response = requests.put(
        f"{BASE_URL}/profiles/{profile_id}/interests",
        json={
            "items": [
                {"slug": "music", "weight": 0.95},
                {"slug": "tech", "weight": 0.85},
                {"slug": "arts", "weight": 0.70},
                {"slug": "social", "weight": 0.60}
            ]
        }
    )
    print_response(response)
    print("\nPreferences saved")
    
    # Step 4: Retrieve user preferences
    print_section("4. Get user's saved preferences")
    print(f"GET /profiles/{profile_id}/interests")
    response = requests.get(f"{BASE_URL}/profiles/{profile_id}/interests")
    print_response(response)
    
    user_interests = response.json()["interests"]
    print("\nUser's interests (sorted by weight):")
    for interest in user_interests:
        bar = "█" * int(interest['weight'] * 20)
        print(f"  {interest['name']:15} {'%.1f' % interest['weight']} {bar}")
    
    # Step 5: Update preferences using header
    print_section("5. Update using X-Profile-Id header")
    print("PUT /profiles/{any-id}/interests with X-Profile-Id header")
    response = requests.put(
        f"{BASE_URL}/profiles/00000000-0000-0000-0000-000000000000/interests",
        headers={"X-Profile-Id": profile_id},
        json={
            "items": [
                {"slug": "music", "weight": 1.0},
                {"slug": "outdoors", "weight": 0.8}
            ]
        }
    )
    print_response(response)
    
    # Verify changes
    response = requests.get(f"{BASE_URL}/profiles/{profile_id}/interests")
    user_interests = response.json()["interests"]
    print("\nUpdated preferences:")
    for interest in user_interests:
        bar = "█" * int(interest['weight'] * 20)
        print(f"  {interest['name']:15} {'%.1f' % interest['weight']} {bar}")
    
    # Step 6: Search for events (original API)
    print_section("6. Search for events (original functionality)")
    print("GET /events?category=music&page_size=3")
    response = requests.get(
        f"{BASE_URL}/events",
        params={
            "category": "music",
            "page_size": 3
        }
    )
    events = response.json()
    print(f"Status: {response.status_code}")
    print(f"\nFound {len(events)} music events:")
    for event in events:
        print(f"  - {event['title'][:50]}...")
        print(f"    Date: {event['start_at']}")
        print(f"    Venue: {event.get('venue_name', 'TBD')}")
    
    print_section("DEMO COMPLETE")
    print("\nNext steps:")
    print("  - Visit http://localhost:8000/docs for interactive API docs")
    print("  - Run 'python test_simple.py' for comprehensive tests")
    print("  - Integration ready for recommendation engine")

if __name__ == "__main__":
    try:
        main()
    except requests.exceptions.ConnectionError:
        print("\nERROR: Cannot connect to server")
        print("Please start the server first:")
        print("  cd events-app/backend")
        print("  python api.py")
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
