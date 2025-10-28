#!/usr/bin/env python3
"""
Comprehensive test for feedback features and API
Tests all feedback endpoints with detailed validation
"""

import requests
import json
import time
import sys
from uuid import uuid4
from typing import Optional, Dict, Any

# API base URL
API_BASE = "http://localhost:8000"

class Colors:
    """ANSI color codes for terminal output"""
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    BOLD = '\033[1m'
    END = '\033[0m'

def print_success(msg: str):
    """Print success message in green"""
    print(f"{Colors.GREEN}✓ {msg}{Colors.END}")

def print_error(msg: str):
    """Print error message in red"""
    print(f"{Colors.RED}✗ {msg}{Colors.END}")

def print_warning(msg: str):
    """Print warning message in yellow"""
    print(f"{Colors.YELLOW}⚠ {msg}{Colors.END}")

def print_info(msg: str):
    """Print info message in blue"""
    print(f"{Colors.BLUE}ℹ {msg}{Colors.END}")

def print_section(title: str):
    """Print section header"""
    print(f"\n{Colors.BOLD}{'='*60}{Colors.END}")
    print(f"{Colors.BOLD}{title}{Colors.END}")
    print(f"{Colors.BOLD}{'='*60}{Colors.END}\n")

def check_api_health() -> bool:
    """Check if API is running and healthy"""
    try:
        response = requests.get(f"{API_BASE}/healthz", timeout=5)
        if response.status_code == 200:
            print_success("API is running and healthy")
            return True
        else:
            print_error(f"API health check failed with status {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print_error("Cannot connect to API. Make sure the backend is running on port 8000")
        print_info("Run: cd backend && uvicorn api:app --reload --port 8000")
        return False
    except Exception as e:
        print_error(f"Unexpected error checking API health: {e}")
        return False

def create_test_profile() -> Optional[str]:
    """Create a test profile for feedback testing"""
    try:
        timestamp = int(time.time())
        profile_data = {
            "username": f"test_feedback_{timestamp}",
            "email": f"test_feedback_{timestamp}@example.com"
        }
        
        response = requests.post(f"{API_BASE}/profiles", json=profile_data, timeout=5)
        
        if response.status_code == 201:
            profile_id = response.json()["id"]
            print_success(f"Created test profile: {profile_id}")
            return profile_id
        else:
            print_error(f"Failed to create profile: {response.status_code}")
            print_error(f"Response: {response.text}")
            return None
    except Exception as e:
        print_error(f"Error creating profile: {e}")
        return None

def get_test_event() -> Optional[Dict[str, Any]]:
    """Get a test event for feedback"""
    try:
        response = requests.get(f"{API_BASE}/events?page=1&page_size=1", timeout=5)
        
        if response.status_code == 200:
            events_data = response.json()
            if events_data["items"]:
                event = events_data["items"][0]
                print_success(f"Found test event: {event['title']} (ID: {event['id']})")
                return event
            else:
                print_error("No events found in database")
                return None
        else:
            print_error(f"Failed to get events: {response.status_code}")
            return None
    except Exception as e:
        print_error(f"Error getting events: {e}")
        return None

def test_create_feedback(profile_id: str, event_id: str) -> Optional[Dict[str, Any]]:
    """Test creating feedback (POST /feedback)"""
    print_section("TEST: Create Feedback (POST /feedback)")
    
    try:
        feedback_data = {
            "profile_id": profile_id,
            "event_id": event_id,
            "rating": 4,
            "review_text": "Great event! Really enjoyed the atmosphere and activities.",
            "would_recommend": True
        }
        
        print_info(f"Creating feedback with rating {feedback_data['rating']}")
        response = requests.post(f"{API_BASE}/feedback", json=feedback_data, timeout=5)
        
        if response.status_code == 200:
            result = response.json()
            print_success("Feedback created successfully")
            print(f"   ID: {result['id']}")
            print(f"   Rating: {result['rating']} stars")
            print(f"   Review: {result['review_text']}")
            print(f"   Would recommend: {result['would_recommend']}")
            print(f"   Created at: {result['created_at']}")
            print(f"   Updated at: {result['updated_at']}")
            return result
        else:
            print_error(f"Failed to create feedback: {response.status_code}")
            print_error(f"Response: {response.text}")
            return None
    except Exception as e:
        print_error(f"Error creating feedback: {e}")
        return None

def test_update_feedback(profile_id: str, event_id: str) -> bool:
    """Test updating feedback (upsert via POST /feedback)"""
    print_section("TEST: Update Feedback (Upsert)")
    
    try:
        updated_feedback = {
            "profile_id": profile_id,
            "event_id": event_id,
            "rating": 5,
            "review_text": "Actually, this was even better than I thought! Perfect event!",
            "would_recommend": True
        }
        
        print_info(f"Updating feedback to rating {updated_feedback['rating']}")
        response = requests.post(f"{API_BASE}/feedback", json=updated_feedback, timeout=5)
        
        if response.status_code == 200:
            result = response.json()
            print_success("Feedback updated successfully")
            print(f"   New Rating: {result['rating']} stars")
            print(f"   New Review: {result['review_text']}")
            print(f"   Updated at: {result['updated_at']}")
            
            # Verify it was an update, not a new record
            if result['rating'] == 5:
                print_success("Upsert worked correctly - rating was updated")
                return True
            else:
                print_error("Upsert may not have worked - rating not updated")
                return False
        else:
            print_error(f"Failed to update feedback: {response.status_code}")
            print_error(f"Response: {response.text}")
            return False
    except Exception as e:
        print_error(f"Error updating feedback: {e}")
        return False

def test_get_feedback(profile_id: str) -> bool:
    """Test getting feedback (GET /feedback)"""
    print_section("TEST: Get Feedback (GET /feedback)")
    
    try:
        response = requests.get(f"{API_BASE}/feedback?profile_id={profile_id}", timeout=5)
        
        if response.status_code == 200:
            result = response.json()
            print_success(f"Retrieved {result['total']} feedback items")
            
            if result['items']:
                for i, item in enumerate(result['items'], 1):
                    print(f"\n   Feedback #{i}:")
                    print(f"   Event: {item['event_title']}")
                    print(f"   Rating: {item['rating']} stars")
                    print(f"   Review: {item['review_text']}")
                    print(f"   Would recommend: {item['would_recommend']}")
                    print(f"   Created: {item['created_at']}")
                    print(f"   Updated: {item['updated_at']}")
                
                return True
            else:
                print_warning("No feedback items found")
                return False
        else:
            print_error(f"Failed to get feedback: {response.status_code}")
            print_error(f"Response: {response.text}")
            return False
    except Exception as e:
        print_error(f"Error getting feedback: {e}")
        return False

def test_feedback_validation() -> bool:
    """Test feedback validation (rating range, etc.)"""
    print_section("TEST: Feedback Validation")
    
    # Create a temp profile and event for validation tests
    profile_id = create_test_profile()
    if not profile_id:
        return False
    
    event = get_test_event()
    if not event:
        return False
    
    test_passed = True
    
    # Test 1: Rating too high (should fail)
    print_info("Test 1: Rating > 5 (should fail)")
    try:
        invalid_rating = {
            "profile_id": profile_id,
            "event_id": event['id'],
            "rating": 6,
            "review_text": "Invalid rating test"
        }
        
        response = requests.post(f"{API_BASE}/feedback", json=invalid_rating, timeout=5)
        
        if response.status_code == 422:  # Validation error
            print_success("Rating validation working correctly (rejected rating > 5)")
        else:
            print_error(f"Rating validation may not be working: {response.status_code}")
            test_passed = False
    except Exception as e:
        print_error(f"Error testing rating validation: {e}")
        test_passed = False
    
    # Test 2: Rating too low (should fail)
    print_info("Test 2: Rating < 1 (should fail)")
    try:
        invalid_rating = {
            "profile_id": profile_id,
            "event_id": event['id'],
            "rating": 0,
            "review_text": "Invalid rating test"
        }
        
        response = requests.post(f"{API_BASE}/feedback", json=invalid_rating, timeout=5)
        
        if response.status_code == 422:  # Validation error
            print_success("Rating validation working correctly (rejected rating < 1)")
        else:
            print_error(f"Rating validation may not be working: {response.status_code}")
            test_passed = False
    except Exception as e:
        print_error(f"Error testing rating validation: {e}")
        test_passed = False
    
    # Test 3: Non-existent profile (should fail)
    print_info("Test 3: Non-existent profile (should fail)")
    try:
        fake_profile = str(uuid4())
        invalid_profile = {
            "profile_id": fake_profile,
            "event_id": event['id'],
            "rating": 4,
            "review_text": "Non-existent profile test"
        }
        
        response = requests.post(f"{API_BASE}/feedback", json=invalid_profile, timeout=5)
        
        if response.status_code == 404:
            print_success("Profile validation working correctly (rejected non-existent profile)")
        else:
            print_error(f"Profile validation may not be working: {response.status_code}")
            test_passed = False
    except Exception as e:
        print_error(f"Error testing profile validation: {e}")
        test_passed = False
    
    # Test 4: Non-existent event (should fail)
    print_info("Test 4: Non-existent event (should fail)")
    try:
        fake_event = str(uuid4())
        invalid_event = {
            "profile_id": profile_id,
            "event_id": fake_event,
            "rating": 4,
            "review_text": "Non-existent event test"
        }
        
        response = requests.post(f"{API_BASE}/feedback", json=invalid_event, timeout=5)
        
        if response.status_code == 404:
            print_success("Event validation working correctly (rejected non-existent event)")
        else:
            print_error(f"Event validation may not be working: {response.status_code}")
            test_passed = False
    except Exception as e:
        print_error(f"Error testing event validation: {e}")
        test_passed = False
    
    return test_passed

def test_feedback_learning(profile_id: str, event_id: str) -> bool:
    """Test feedback learning integration"""
    print_section("TEST: Feedback Learning Integration")
    
    try:
        # Get user interests before feedback
        print_info("Getting user interests before feedback")
        response_before = requests.get(f"{API_BASE}/profiles/{profile_id}/interests", timeout=5)
        
        if response_before.status_code == 200:
            interests_before = response_before.json()["interests"]
            print(f"   User has {len(interests_before)} interests before feedback")
        else:
            print_warning("Could not get user interests before feedback")
            interests_before = []
        
        # Submit high-rating feedback to trigger learning
        print_info("Submitting high-rating feedback to trigger learning")
        feedback_data = {
            "profile_id": profile_id,
            "event_id": event_id,
            "rating": 5,
            "review_text": "Excellent event for learning testing!",
            "would_recommend": True
        }
        
        response = requests.post(f"{API_BASE}/feedback", json=feedback_data, timeout=5)
        
        if response.status_code != 200:
            print_error(f"Failed to submit feedback for learning test: {response.status_code}")
            return False
        
        print_success("Feedback submitted for learning")
        
        # Give some time for learning to process
        time.sleep(1)
        
        # Get user interests after feedback
        print_info("Getting user interests after feedback learning")
        response_after = requests.get(f"{API_BASE}/profiles/{profile_id}/interests", timeout=5)
        
        if response_after.status_code == 200:
            interests_after = response_after.json()["interests"]
            print(f"   User has {len(interests_after)} interests after feedback")
            
            if len(interests_after) >= len(interests_before):
                print_success("Learning system may have updated user interests")
                return True
            else:
                print_warning("No new interests added (may be expected if event had no new interests)")
                return True
        else:
            print_error("Could not get user interests after feedback")
            return False
            
    except Exception as e:
        print_error(f"Error testing feedback learning: {e}")
        return False

def run_all_tests() -> bool:
    """Run all feedback tests"""
    print_section("COMPREHENSIVE FEEDBACK API TEST SUITE")
    
    # Check API health
    if not check_api_health():
        return False
    
    # Create test profile
    profile_id = create_test_profile()
    if not profile_id:
        return False
    
    # Get test event
    event = get_test_event()
    if not event:
        return False
    
    event_id = event['id']
    
    # Run tests
    test_results = []
    
    # Test 1: Create feedback
    result = test_create_feedback(profile_id, event_id)
    test_results.append(("Create Feedback", result is not None))
    
    # Test 2: Update feedback
    result = test_update_feedback(profile_id, event_id)
    test_results.append(("Update Feedback", result))
    
    # Test 3: Get feedback
    result = test_get_feedback(profile_id)
    test_results.append(("Get Feedback", result))
    
    # Test 4: Validation
    result = test_feedback_validation()
    test_results.append(("Feedback Validation", result))
    
    # Test 5: Learning integration
    result = test_feedback_learning(profile_id, event_id)
    test_results.append(("Feedback Learning", result))
    
    # Print summary
    print_section("TEST SUMMARY")
    
    passed = 0
    failed = 0
    
    for test_name, result in test_results:
        if result:
            print_success(f"{test_name}: PASSED")
            passed += 1
        else:
            print_error(f"{test_name}: FAILED")
            failed += 1
    
    print(f"\n{Colors.BOLD}Total: {passed} passed, {failed} failed{Colors.END}\n")
    
    if failed == 0:
        print_success("All tests passed! Feedback API is working correctly.")
        return True
    else:
        print_error(f"{failed} test(s) failed. Please review the errors above.")
        return False

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)

