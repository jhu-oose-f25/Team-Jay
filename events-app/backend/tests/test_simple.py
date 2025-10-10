"""
Simple direct test of API functions without needing to run server
Tests the core logic of Person B tasks
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from api import app
from fastapi.testclient import TestClient
from uuid import uuid4
import random

client = TestClient(app)

def random_username():
    """Generate a random username to avoid conflicts"""
    return f"user_{random.randint(10000, 99999)}"

def test_b1_create_profile():
    """[B1] POST /profiles - Create profile"""
    print("\n[B1] Testing POST /profiles...")
    response = client.post(
        "/profiles",
        json={"username": random_username(), "email": f"test{random.randint(1000,9999)}@example.com"}
    )
    print(f"  Status: {response.status_code}")
    print(f"  Response: {response.json()}")
    assert response.status_code == 201
    assert "id" in response.json()
    print("  Profile created successfully")
    return response.json()["id"]


def test_b2_get_interests():
    """[B2] GET /interests - Get interest catalog"""
    print("\n[B2] Testing GET /interests...")
    response = client.get("/interests")
    print(f"  Status: {response.status_code}")
    data = response.json()
    print(f"  Found {len(data)} interests")
    assert response.status_code == 200
    assert len(data) >= 6  # Should have at least 6 interests
    print(f"  Sample: {data[0]['name']} ({data[0]['slug']})")
    print("  Interests retrieved successfully")
    return data


def test_b3_put_interests(profile_id):
    """[B3] PUT /profiles/{id}/interests - Set preferences"""
    print(f"\n[B3] Testing PUT /profiles/{profile_id}/interests...")
    response = client.put(
        f"/profiles/{profile_id}/interests",
        json={
            "items": [
                {"slug": "music", "weight": 0.9},
                {"slug": "tech", "weight": 0.7},
                {"slug": "arts", "weight": 0.5}
            ]
        }
    )
    print(f"  Status: {response.status_code}")
    print(f"  Response: {response.json()}")
    assert response.status_code == 200
    print("  Interests set successfully")


def test_b4_get_profile_interests(profile_id):
    """[B4] GET /profiles/{id}/interests - Get preferences"""
    print(f"\n[B4] Testing GET /profiles/{profile_id}/interests...")
    response = client.get(f"/profiles/{profile_id}/interests")
    print(f"  Status: {response.status_code}")
    data = response.json()
    print(f"  User has {len(data['interests'])} interests:")
    for interest in data['interests']:
        print(f"    - {interest['name']} ({interest['slug']}): {interest['weight']}")
    assert response.status_code == 200
    assert len(data['interests']) == 3
    print("  Interests retrieved successfully")


def test_b5_header_support():
    """[B5] X-Profile-Id header support"""
    print("\n[B5] Testing X-Profile-Id header support...")
    
    # Create profile
    profile_response = client.post(
        "/profiles",
        json={"username": random_username(), "email": f"header{random.randint(1000,9999)}@example.com"}
    )
    profile_id = profile_response.json()["id"]
    
    # Test GET /interests with header
    response = client.get(
        "/interests",
        headers={"X-Profile-Id": profile_id}
    )
    print(f"  GET /interests with header: {response.status_code}")
    assert response.status_code == 200
    
    # Test PUT with header (header overrides path)
    dummy_id = str(uuid4())
    response = client.put(
        f"/profiles/{dummy_id}/interests",
        headers={"X-Profile-Id": profile_id},
        json={"items": [{"slug": "music", "weight": 0.8}]}
    )
    print(f"  PUT with header override: {response.status_code}")
    assert response.status_code == 200
    
    # Verify it was set on correct profile
    get_response = client.get(f"/profiles/{profile_id}/interests")
    assert get_response.json()["interests"][0]["slug"] == "music"
    
    print("  Header support working")


def test_error_cases():
    """Test error handling"""
    print("\n[Error Cases] Testing error handling...")
    
    # Test 404 on invalid profile
    fake_id = str(uuid4())
    response = client.put(
        f"/profiles/{fake_id}/interests",
        json={"items": [{"slug": "music", "weight": 0.5}]}
    )
    print(f"  Invalid profile: {response.status_code} (expected 404)")
    assert response.status_code == 404
    
    # Test 422 on invalid interest slug
    profile_response = client.post("/profiles", json={})
    profile_id = profile_response.json()["id"]
    
    response = client.put(
        f"/profiles/{profile_id}/interests",
        json={"items": [{"slug": "invalid_interest", "weight": 0.5}]}
    )
    print(f"  Invalid interest: {response.status_code} (expected 422)")
    assert response.status_code == 422
    
    # Test 400 on malformed UUID in header
    response = client.get(
        "/interests",
        headers={"X-Profile-Id": "not-a-uuid"}
    )
    print(f"  Malformed UUID header: {response.status_code} (expected 400)")
    assert response.status_code == 400
    
    print("  Error handling working")


def main():
    """Run all tests for Person B tasks"""
    print("=" * 60)
    print("PERSON B - PROFILES & INTERESTS API TESTS")
    print("=" * 60)
    
    try:
        # B1: Create profile
        profile_id = test_b1_create_profile()
        
        # B2: Get interests catalog
        test_b2_get_interests()
        
        # B3: Set profile interests
        test_b3_put_interests(profile_id)
        
        # B4: Get profile interests
        test_b4_get_profile_interests(profile_id)
        
        # B5: Header support
        test_b5_header_support()
        
        # Error cases
        test_error_cases()
        
        print("\n" + "=" * 60)
        print("ALL TESTS PASSED - Person B tasks complete")
        print("=" * 60)
        
    except AssertionError as e:
        print(f"\nTEST FAILED: {e}")
        raise
    except Exception as e:
        print(f"\nERROR: {e}")
        raise


if __name__ == "__main__":
    main()
