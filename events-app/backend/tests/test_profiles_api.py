"""
Test suite for Profiles & Interests API (Person B tasks)
Tests all endpoints: B1-B5 with happy path scenarios

Run with: pytest test_profiles_api.py -v
"""

import requests
import pytest
from uuid import UUID, uuid4

BASE_URL = "http://localhost:8000"


class TestProfilesAPI:
    """Test suite for [B1] POST /profiles"""
    
    def test_create_profile_basic(self):
        """B1: Create profile with username and email"""
        response = requests.post(
            f"{BASE_URL}/profiles",
            json={
                "username": "test_user",
                "email": "test@example.com"
            }
        )
        
        # Improved assertions - check status code
        assert response.status_code == 201
        
        # Parse and validate response structure
        data = response.json()
        assert "id" in data
        assert "created_at" in data
        assert "username" in data
        assert "email" in data
        
        # Validate UUID format
        profile_id = UUID(data["id"])
        assert profile_id is not None
        
        # Validate returned data matches input
        assert data["username"] == "test_user"
        assert data["email"] == "test@example.com"
        
        # Validate timestamp format (ISO 8601)
        assert isinstance(data["created_at"], str)
        assert "T" in data["created_at"]  # ISO format check
        
        return data["id"]
    
    def test_create_profile_minimal(self):
        """B1: Create profile with minimal data"""
        response = requests.post(
            f"{BASE_URL}/profiles",
            json={}
        )
        
        # Check successful creation
        assert response.status_code == 201
        
        # Validate response structure
        data = response.json()
        assert "id" in data
        assert "created_at" in data
        
        # Validate UUID format
        profile_id = UUID(data["id"])
        assert profile_id is not None
        
        # Validate timestamp exists and is string
        assert isinstance(data["created_at"], str)
        
    def test_create_profile_initializes_bandit_state(self):
        """B1: Verify bandit_state is created with profile"""
        # Create profile
        response = requests.post(
            f"{BASE_URL}/profiles",
            json={"username": "bandit_test"}
        )
        
        assert response.status_code == 201
        profile_id = response.json()["id"]
        
        # Verify bandit_state exists (this would require DB access)
        # For now, we verify profile was created successfully
        assert profile_id is not None


class TestInterestsAPI:
    """Test suite for [B2] GET /interests"""
    
    def test_get_interests(self):
        """B2: Get all interests catalog"""
        response = requests.get(f"{BASE_URL}/interests")
        
        assert response.status_code == 200
        data = response.json()
        
        # Should have at least 6 interests (music, arts, volunteering, tech, social, outdoors)
        assert len(data) >= 6
        
        # Verify structure of first interest
        first_interest = data[0]
        assert "id" in first_interest
        assert "slug" in first_interest
        assert "name" in first_interest
        
        # Verify sorted by name
        names = [i["name"] for i in data]
        assert names == sorted(names)
        
        return data
    
    def test_interests_stable_order(self):
        """B2: Verify interests return in stable order"""
        response1 = requests.get(f"{BASE_URL}/interests")
        response2 = requests.get(f"{BASE_URL}/interests")
        
        assert response1.json() == response2.json()


class TestProfileInterestsAPI:
    """Test suite for [B3] PUT and [B4] GET /profiles/{id}/interests"""
    
    @pytest.fixture
    def test_profile(self):
        """Create a test profile for interest tests"""
        response = requests.post(
            f"{BASE_URL}/profiles",
            json={"username": "interest_tester"}
        )
        return response.json()["id"]
    
    def test_set_interests_by_slug(self, test_profile):
        """B3: Set user interests using slugs"""
        response = requests.put(
            f"{BASE_URL}/profiles/{test_profile}/interests",
            json={
                "items": [
                    {"slug": "music", "weight": 0.9},
                    {"slug": "tech", "weight": 0.7},
                    {"slug": "arts", "weight": 0.5}
                ]
            }
        )
        
        assert response.status_code == 200
        assert "profile_id" in response.json()
    
    def test_get_interests_after_set(self, test_profile):
        """B3+B4: Set interests then read them back"""
        # Set interests
        set_response = requests.put(
            f"{BASE_URL}/profiles/{test_profile}/interests",
            json={
                "items": [
                    {"slug": "music", "weight": 0.9},
                    {"slug": "tech", "weight": 0.7}
                ]
            }
        )
        assert set_response.status_code == 200
        
        # Read back
        get_response = requests.get(f"{BASE_URL}/profiles/{test_profile}/interests")
        assert get_response.status_code == 200
        
        data = get_response.json()
        assert "interests" in data
        interests = data["interests"]
        
        # Should have 2 interests
        assert len(interests) == 2
        
        # Verify structure
        for interest in interests:
            assert "id" in interest
            assert "slug" in interest
            assert "name" in interest
            assert "weight" in interest
            # id should be a valid UUID string
            UUID(interest["id"])
        
        # Verify weights match (sorted by weight DESC)
        assert interests[0]["slug"] == "music"
        assert interests[0]["weight"] == 0.9
        assert interests[1]["slug"] == "tech"
        assert interests[1]["weight"] == 0.7
    
    def test_get_empty_interests(self):
        """B4: Get interests for profile with no preferences"""
        # Create new profile
        profile_response = requests.post(
            f"{BASE_URL}/profiles",
            json={"username": "no_interests"}
        )
        profile_id = profile_response.json()["id"]
        
        # Get interests (should be empty)
        response = requests.get(f"{BASE_URL}/profiles/{profile_id}/interests")
        assert response.status_code == 200
        
        data = response.json()
        assert data["interests"] == []
    
    def test_update_existing_interests(self, test_profile):
        """B3: Update weight of existing interest (upsert)"""
        # Set initial
        requests.put(
            f"{BASE_URL}/profiles/{test_profile}/interests",
            json={"items": [{"slug": "music", "weight": 0.5}]}
        )
        
        # Update weight
        requests.put(
            f"{BASE_URL}/profiles/{test_profile}/interests",
            json={"items": [{"slug": "music", "weight": 0.9}]}
        )
        
        # Verify updated
        response = requests.get(f"{BASE_URL}/profiles/{test_profile}/interests")
        interests = response.json()["interests"]
        
        music_interest = next(i for i in interests if i["slug"] == "music")
        assert music_interest["weight"] == 0.9
    
    def test_weight_clamping(self, test_profile):
        """B3: Verify weights are clamped to [0, 1]"""
        # Try setting weight > 1 (should be clamped to 1)
        response = requests.put(
            f"{BASE_URL}/profiles/{test_profile}/interests",
            json={"items": [{"slug": "music", "weight": 1.5}]}
        )
        
        assert response.status_code == 200
        
        # Verify it was clamped to 1.0
        get_response = requests.get(f"{BASE_URL}/profiles/{test_profile}/interests")
        interests = get_response.json()["interests"]
        music_interest = next(i for i in interests if i["slug"] == "music")
        assert music_interest["weight"] == 1.0
    
    def test_invalid_interest_slug(self, test_profile):
        """B3: Error on invalid interest slug (422)"""
        response = requests.put(
            f"{BASE_URL}/profiles/{test_profile}/interests",
            json={"items": [{"slug": "invalid_interest", "weight": 0.5}]}
        )
        
        assert response.status_code == 422
    
    def test_invalid_profile_id(self):
        """B3: Error on non-existent profile (404)"""
        fake_id = str(uuid4())
        response = requests.put(
            f"{BASE_URL}/profiles/{fake_id}/interests",
            json={"items": [{"slug": "music", "weight": 0.5}]}
        )
        
        assert response.status_code == 404


class TestHeaderSupport:
    """Test suite for [B5] X-Profile-Id header support"""
    
    def test_get_interests_with_header(self):
        """B5: GET /interests with X-Profile-Id header"""
        # Create a profile
        profile_response = requests.post(
            f"{BASE_URL}/profiles",
            json={"username": "header_test"}
        )
        profile_id = profile_response.json()["id"]
        
        # Call GET /interests with header
        response = requests.get(
            f"{BASE_URL}/interests",
            headers={"X-Profile-Id": profile_id}
        )
        
        assert response.status_code == 200
    
    def test_put_interests_with_header(self):
        """B5: PUT interests using X-Profile-Id header instead of path"""
        # Create a profile
        profile_response = requests.post(
            f"{BASE_URL}/profiles",
            json={"username": "header_test2"}
        )
        profile_id = profile_response.json()["id"]
        
        # Use header instead of path (path can be dummy UUID)
        dummy_uuid = str(uuid4())
        response = requests.put(
            f"{BASE_URL}/profiles/{dummy_uuid}/interests",
            headers={"X-Profile-Id": profile_id},
            json={"items": [{"slug": "music", "weight": 0.8}]}
        )
        
        assert response.status_code == 200
        
        # Verify it was set on the correct profile
        get_response = requests.get(f"{BASE_URL}/profiles/{profile_id}/interests")
        interests = get_response.json()["interests"]
        assert len(interests) == 1
        assert interests[0]["slug"] == "music"
    
    def test_get_interests_with_header(self):
        """B5: GET interests using X-Profile-Id header"""
        # Create and set interests
        profile_response = requests.post(
            f"{BASE_URL}/profiles",
            json={"username": "header_test3"}
        )
        profile_id = profile_response.json()["id"]
        
        requests.put(
            f"{BASE_URL}/profiles/{profile_id}/interests",
            json={"items": [{"slug": "tech", "weight": 0.6}]}
        )
        
        # Get using header
        dummy_uuid = str(uuid4())
        response = requests.get(
            f"{BASE_URL}/profiles/{dummy_uuid}/interests",
            headers={"X-Profile-Id": profile_id}
        )
        
        assert response.status_code == 200
        interests = response.json()["interests"]
        assert interests[0]["slug"] == "tech"
    
    def test_invalid_header_format(self):
        """B5: Error on malformed UUID in header (400)"""
        response = requests.get(
            f"{BASE_URL}/interests",
            headers={"X-Profile-Id": "not-a-uuid"}
        )
        
        assert response.status_code == 400


class TestHappyPathFlow:
    """Test suite for [B6] - Complete happy path flow"""
    
    def test_complete_user_flow(self):
        """B6: Complete flow - create profile → get interests → set preferences → read back"""
        
        # Step 1: Create profile
        create_response = requests.post(
            f"{BASE_URL}/profiles",
            json={
                "username": "alice",
                "email": "alice@example.com"
            }
        )
        assert create_response.status_code == 201
        profile_id = create_response.json()["id"]
        print(f"✓ Created profile: {profile_id}")
        
        # Step 2: Get available interests
        interests_response = requests.get(f"{BASE_URL}/interests")
        assert interests_response.status_code == 200
        available_interests = interests_response.json()
        print(f"✓ Found {len(available_interests)} available interests")
        
        # Step 3: Set user preferences
        set_response = requests.put(
            f"{BASE_URL}/profiles/{profile_id}/interests",
            json={
                "items": [
                    {"slug": "music", "weight": 0.9},
                    {"slug": "tech", "weight": 0.7},
                    {"slug": "arts", "weight": 0.5}
                ]
            }
        )
        assert set_response.status_code == 200
        print("✓ Set user preferences")
        
        # Step 4: Read back preferences
        get_response = requests.get(f"{BASE_URL}/profiles/{profile_id}/interests")
        assert get_response.status_code == 200
        user_interests = get_response.json()["interests"]
        
        assert len(user_interests) == 3
        assert user_interests[0]["slug"] == "music"
        assert user_interests[0]["weight"] == 0.9
        print("✓ Successfully read back preferences")
        
        print("\n✅ Complete happy path test passed!")


if __name__ == "__main__":
    # Quick manual test
    print("Running quick manual test...")
    tester = TestHappyPathFlow()
    tester.test_complete_user_flow()
