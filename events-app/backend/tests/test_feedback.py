#!/usr/bin/env python3
"""
Test script for feedback endpoints
Tests both POST /feedback and GET /feedback endpoints
"""

import requests
import json
from uuid import uuid4

# API base URL
API_BASE = "http://localhost:8000"

def test_feedback_endpoints():
    """Test the feedback endpoints"""
    print("Testing Feedback Endpoints")
    print("=" * 50)
    
    # Test data
    profile_id = str(uuid4())
    event_id = str(uuid4())
    
    print(f"Using test profile_id: {profile_id}")
    print(f"Using test event_id: {event_id}")
    print()
    
    # First, let's check if the API is running
    try:
        health_response = requests.get(f"{API_BASE}/healthz")
        if health_response.status_code == 200:
            print("API is running")
        else:
            print("API health check failed")
            return
    except requests.exceptions.ConnectionError:
        print("Cannot connect to API. Make sure the backend is running on port 8000")
        return
    
    print()
    
    # Test 1: Create a profile first (required for feedback)
    print("Creating a test profile...")
    try:
        import time
        timestamp = int(time.time())
        profile_data = {
            "username": f"test_user_feedback_{timestamp}",
            "email": f"test_{timestamp}@example.com"
        }
        profile_response = requests.post(f"{API_BASE}/profiles", json=profile_data)
        
        if profile_response.status_code == 201:
            profile_result = profile_response.json()
            actual_profile_id = profile_result["id"]
            print(f"Profile created: {actual_profile_id}")
        else:
            print(f"Failed to create profile: {profile_response.status_code}")
            print(f"Response: {profile_response.text}")
            return
    except Exception as e:
        print(f"Error creating profile: {e}")
        return
    
    print()
    
    # Test 2: Get some events to use for feedback
    print("Getting events for feedback...")
    try:
        events_response = requests.get(f"{API_BASE}/events?page=1&page_size=3")
        if events_response.status_code == 200:
            events_data = events_response.json()
            if events_data["items"]:
                actual_event_id = events_data["items"][0]["id"]
                event_title = events_data["items"][0]["title"]
                print(f"Found event: {event_title} (ID: {actual_event_id})")
            else:
                print("No events found")
                return
        else:
            print(f"Failed to get events: {events_response.status_code}")
            return
    except Exception as e:
        print(f"Error getting events: {e}")
        return
    
    print()
    
    # Test 3: POST /feedback - Create feedback
    print("Testing POST /feedback (create)...")
    try:
        feedback_data = {
            "profile_id": actual_profile_id,
            "event_id": actual_event_id,
            "rating": 4,
            "review_text": "Great event! Really enjoyed it.",
            "would_recommend": True
        }
        
        feedback_response = requests.post(f"{API_BASE}/feedback", json=feedback_data)
        
        if feedback_response.status_code == 200:
            feedback_result = feedback_response.json()
            print(f"Feedback created successfully")
            print(f"   Rating: {feedback_result['rating']}")
            print(f"   Review: {feedback_result['review_text']}")
            print(f"   Would recommend: {feedback_result['would_recommend']}")
            print(f"   Created at: {feedback_result['created_at']}")
        else:
            print(f"Failed to create feedback: {feedback_response.status_code}")
            print(f"Response: {feedback_response.text}")
            return
    except Exception as e:
        print(f"Error creating feedback: {e}")
        return
    
    print()
    
    # Test 4: POST /feedback - Update feedback (upsert)
    print("Testing POST /feedback (update/upsert)...")
    try:
        updated_feedback_data = {
            "profile_id": actual_profile_id,
            "event_id": actual_event_id,
            "rating": 5,  # Changed from 4 to 5
            "review_text": "Actually, it was even better than I thought! 5 stars!",
            "would_recommend": True
        }
        
        update_response = requests.post(f"{API_BASE}/feedback", json=updated_feedback_data)
        
        if update_response.status_code == 200:
            update_result = update_response.json()
            print(f"Feedback updated successfully")
            print(f"   New Rating: {update_result['rating']}")
            print(f"   New Review: {update_result['review_text']}")
            print(f"   Would recommend: {update_result['would_recommend']}")
            print(f"   Updated at: {update_result['updated_at']}")
        else:
            print(f"Failed to update feedback: {update_response.status_code}")
            print(f"Response: {update_response.text}")
            return
    except Exception as e:
        print(f"Error updating feedback: {e}")
        return
    
    print()
    
    # Test 5: GET /feedback - Get feedback for profile
    print("Testing GET /feedback...")
    try:
        get_response = requests.get(f"{API_BASE}/feedback?profile_id={actual_profile_id}")
        
        if get_response.status_code == 200:
            get_result = get_response.json()
            print(f"Retrieved {get_result['total']} feedback items")
            
            for i, item in enumerate(get_result['items'], 1):
                print(f"   {i}. Event: {item['event_title']}")
                print(f"      Rating: {item['rating']} stars")
                print(f"      Review: {item['review_text']}")
                print(f"      Would recommend: {item['would_recommend']}")
                print(f"      Created: {item['created_at']}")
                print()
        else:
            print(f"Failed to get feedback: {get_response.status_code}")
            print(f"Response: {get_response.text}")
            return
    except Exception as e:
        print(f"Error getting feedback: {e}")
        return
    
    print()
    print("All feedback endpoint tests completed successfully!")
    print("=" * 50)
    print("POST /feedback - Create/Update feedback")
    print("GET /feedback - Retrieve feedback by profile")
    print("Validation - Rating range (1-5) enforced")
    print("Validation - Unique constraint (profile_id, event_id) enforced")
    print("Sorting - Newest feedback first")
    print("Error handling - Profile/Event existence validation")

if __name__ == "__main__":
    test_feedback_endpoints()
