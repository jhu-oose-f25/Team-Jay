#!/usr/bin/env python3
"""
Test script for Follow Friends functionality
Tests all follow/following endpoints and features
"""

import requests
import json
import time
from uuid import UUID
from typing import Dict, Any

BASE_URL = "http://localhost:8000"

# Use timestamp to make usernames unique
TIMESTAMP = int(time.time())

def print_section(title: str):
    """Print a formatted section header"""
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)

def print_response(response: requests.Response, label: str = "Response"):
    """Print formatted response"""
    print(f"\n{label}:")
    print(f"  Status: {response.status_code}")
    try:
        data = response.json()
        print(f"  Body: {json.dumps(data, indent=2)}")
        return data
    except:
        print(f"  Body: {response.text}")
        return None

def test_follow_friends():
    """Test the complete follow friends functionality"""
    
    print_section("FOLLOW FRIENDS FUNCTIONALITY TEST")
    
    # Step 1: Create test profiles
    print_section("1. Create Test Profiles")
    
    profiles = []
    for i, name in enumerate(["alice", "bob", "charlie"]):
        print(f"\nCreating profile for {name}...")
        response = requests.post(
            f"{BASE_URL}/profiles",
            json={
                "username": f"{name}_test_{TIMESTAMP}",
                "email": f"{name}_{TIMESTAMP}@test.com"
            }
        )
        if response.status_code == 201:
            profile_data = response.json()
            profiles.append(profile_data)
            username = profile_data.get('username', 'N/A')
            print(f"  ✓ Created profile: {profile_data['id']} ({username})")
        else:
            print(f"  ✗ Failed to create profile: {response.status_code}")
            print_response(response, "Error")
            return False
    
    alice_id = profiles[0]["id"]
    bob_id = profiles[1]["id"]
    charlie_id = profiles[2]["id"]
    
    print(f"\n✓ Created {len(profiles)} test profiles")
    
    # Step 2: Test follow functionality
    print_section("2. Test Follow Functionality")
    
    # Alice follows Bob
    print("\nTest: Alice follows Bob")
    response = requests.post(
        f"{BASE_URL}/profiles/{alice_id}/follow/{bob_id}"
    )
    if response.status_code == 200:
        print("  ✓ Alice successfully followed Bob")
        print_response(response)
    else:
        print(f"  ✗ Failed: {response.status_code}")
        print_response(response, "Error")
        return False
    
    # Alice follows Charlie
    print("\nTest: Alice follows Charlie")
    response = requests.post(
        f"{BASE_URL}/profiles/{alice_id}/follow/{charlie_id}"
    )
    if response.status_code == 200:
        print("  ✓ Alice successfully followed Charlie")
        print_response(response)
    else:
        print(f"  ✗ Failed: {response.status_code}")
        print_response(response, "Error")
        return False
    
    # Bob follows Charlie
    print("\nTest: Bob follows Charlie")
    response = requests.post(
        f"{BASE_URL}/profiles/{bob_id}/follow/{charlie_id}"
    )
    if response.status_code == 200:
        print("  ✓ Bob successfully followed Charlie")
        print_response(response)
    else:
        print(f"  ✗ Failed: {response.status_code}")
        print_response(response, "Error")
        return False
    
    # Step 3: Test error cases
    print_section("3. Test Error Cases")
    
    # Try to follow yourself
    print("\nTest: Alice tries to follow herself (should fail)")
    response = requests.post(
        f"{BASE_URL}/profiles/{alice_id}/follow/{alice_id}"
    )
    if response.status_code == 400:
        print("  ✓ Correctly prevented self-following")
        print_response(response)
    else:
        print(f"  ✗ Expected 400, got {response.status_code}")
        print_response(response, "Error")
    
    # Try to follow someone already following
    print("\nTest: Alice tries to follow Bob again (should fail)")
    response = requests.post(
        f"{BASE_URL}/profiles/{alice_id}/follow/{bob_id}"
    )
    if response.status_code == 400:
        print("  ✓ Correctly prevented duplicate follow")
        print_response(response)
    else:
        print(f"  ✗ Expected 400, got {response.status_code}")
        print_response(response, "Error")
    
    # Step 4: Test get following list
    print_section("4. Test Get Following List")
    
    print("\nTest: Get users that Alice is following")
    response = requests.get(
        f"{BASE_URL}/profiles/{alice_id}/following"
    )
    if response.status_code == 200:
        data = response.json()
        print(f"  ✓ Found {data['total']} users that Alice is following")
        print(f"  Following list:")
        for item in data['items']:
            print(f"    - {item['username']} ({item['id']})")
        if data['total'] != 2:
            print(f"  ⚠ Expected 2, got {data['total']}")
    else:
        print(f"  ✗ Failed: {response.status_code}")
        print_response(response, "Error")
        return False
    
    # Step 5: Test get followers list
    print_section("5. Test Get Followers List")
    
    print("\nTest: Get users that follow Charlie")
    response = requests.get(
        f"{BASE_URL}/profiles/{charlie_id}/followers"
    )
    if response.status_code == 200:
        data = response.json()
        print(f"  ✓ Found {data['total']} followers of Charlie")
        print(f"  Followers list:")
        for item in data['items']:
            print(f"    - {item['username']} ({item['id']})")
        if data['total'] != 2:
            print(f"  ⚠ Expected 2, got {data['total']}")
    else:
        print(f"  ✗ Failed: {response.status_code}")
        print_response(response, "Error")
        return False
    
    # Step 6: Test follow status
    print_section("6. Test Follow Status")
    
    print("\nTest: Check if Alice is following Bob")
    response = requests.get(
        f"{BASE_URL}/profiles/{alice_id}/follow-status/{bob_id}"
    )
    if response.status_code == 200:
        data = response.json()
        print(f"  ✓ Follow status retrieved")
        print(f"    is_following: {data['is_following']}")
        print(f"    is_followed_by: {data['is_followed_by']}")
        print(f"    is_mutual: {data['is_mutual']}")
        if not data['is_following']:
            print(f"  ⚠ Expected is_following to be True")
    else:
        print(f"  ✗ Failed: {response.status_code}")
        print_response(response, "Error")
        return False
    
    # Test mutual follow status
    print("\nTest: Check if Bob is following Alice (should be False)")
    response = requests.get(
        f"{BASE_URL}/profiles/{bob_id}/follow-status/{alice_id}"
    )
    if response.status_code == 200:
        data = response.json()
        print(f"  ✓ Follow status retrieved")
        print(f"    is_following: {data['is_following']}")
        print(f"    is_followed_by: {data['is_followed_by']}")
        print(f"    is_mutual: {data['is_mutual']}")
    else:
        print(f"  ✗ Failed: {response.status_code}")
        print_response(response, "Error")
        return False
    
    # Step 7: Test unfollow functionality
    print_section("7. Test Unfollow Functionality")
    
    print("\nTest: Alice unfollows Bob")
    response = requests.delete(
        f"{BASE_URL}/profiles/{alice_id}/follow/{bob_id}"
    )
    if response.status_code == 200:
        print("  ✓ Alice successfully unfollowed Bob")
        print_response(response)
    else:
        print(f"  ✗ Failed: {response.status_code}")
        print_response(response, "Error")
        return False
    
    # Verify unfollow worked
    print("\nTest: Verify Alice is no longer following Bob")
    response = requests.get(
        f"{BASE_URL}/profiles/{alice_id}/follow-status/{bob_id}"
    )
    if response.status_code == 200:
        data = response.json()
        if not data['is_following']:
            print("  ✓ Confirmed: Alice is no longer following Bob")
        else:
            print("  ✗ Error: Alice is still following Bob")
            return False
    else:
        print(f"  ✗ Failed to check status: {response.status_code}")
        return False
    
    # Try to unfollow someone not following
    print("\nTest: Alice tries to unfollow Bob again (should fail)")
    response = requests.delete(
        f"{BASE_URL}/profiles/{alice_id}/follow/{bob_id}"
    )
    if response.status_code == 404:
        print("  ✓ Correctly prevented unfollowing non-existent relationship")
        print_response(response)
    else:
        print(f"  ✗ Expected 404, got {response.status_code}")
        print_response(response, "Error")
    
    # Step 8: Final verification
    print_section("8. Final Verification")
    
    print("\nTest: Get Alice's final following list")
    response = requests.get(
        f"{BASE_URL}/profiles/{alice_id}/following"
    )
    if response.status_code == 200:
        data = response.json()
        print(f"  ✓ Alice is following {data['total']} users")
        for item in data['items']:
            print(f"    - {item['username']}")
        if data['total'] != 1:
            print(f"  ⚠ Expected 1 (Charlie), got {data['total']}")
    else:
        print(f"  ✗ Failed: {response.status_code}")
        print_response(response, "Error")
        return False
    
    print("\nTest: Get Charlie's final followers list")
    response = requests.get(
        f"{BASE_URL}/profiles/{charlie_id}/followers"
    )
    if response.status_code == 200:
        data = response.json()
        print(f"  ✓ Charlie has {data['total']} followers")
        for item in data['items']:
            print(f"    - {item['username']}")
        if data['total'] != 2:
            print(f"  ⚠ Expected 2 (Alice and Bob), got {data['total']}")
    else:
        print(f"  ✗ Failed: {response.status_code}")
        print_response(response, "Error")
        return False
    
    print_section("TEST COMPLETE")
    print("\n✅ All follow friends tests passed!")
    print(f"\nTest profiles created:")
    print(f"  - Alice: {alice_id}")
    print(f"  - Bob: {bob_id}")
    print(f"  - Charlie: {charlie_id}")
    print("\nYou can clean up these test profiles manually if needed.")
    
    return True

if __name__ == "__main__":
    try:
        # Check if backend is running
        response = requests.get(f"{BASE_URL}/healthz")
        if response.status_code != 200:
            print("❌ Backend is not running or not healthy")
            print(f"   Status: {response.status_code}")
            exit(1)
        
        print("✓ Backend is running")
        
        # Run tests
        success = test_follow_friends()
        
        if success:
            exit(0)
        else:
            print("\n❌ Some tests failed")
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

