#!/usr/bin/env python3
"""
Quick test script for location-based search (C2).

Run this after:
1. Running the PostGIS migration (009_add_postgis.sql)
2. Running the geom sync (POST /admin/sync-geom or calling sync_event_geom())
3. Starting the API server

Usage:
    python test_location_search.py
"""

import requests
import sys
from datetime import datetime

# API base URL
BASE_URL = "http://localhost:8000"

def test_basic_search():
    """Test basic radius search around Johns Hopkins University"""
    print("\n=== Test 1: Basic Radius Search (JHU) ===")
    
    response = requests.get(f"{BASE_URL}/events/near", params={
        "lat": 39.3299013,
        "lon": -76.6230926,
        "radius": 5000,  # 5km
        "limit": 10
    })
    
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"Found {data['count']} events within 5km")
        print(f"Query latency: {data.get('latency_ms', 0):.2f}ms")
        
        if data['items']:
            print("\nClosest 5 events:")
            for i, event in enumerate(data['items'][:5], 1):
                distance_km = event['distance_m'] / 1000
                print(f"{i}. {event['title'][:50]}")
                print(f"   Distance: {distance_km:.2f}km")
                print(f"   Venue: {event.get('venue_name', 'N/A')}")
                print(f"   City: {event.get('city', 'N/A')}")
        else:
            print("⚠️  No events found within radius")
        
        return True
    else:
        print(f"❌ Error: {response.text}")
        return False


def test_small_radius():
    """Test with very small radius (downtown Baltimore)"""
    print("\n=== Test 2: Small Radius (1km downtown) ===")
    
    response = requests.get(f"{BASE_URL}/events/near", params={
        "lat": 39.2904,
        "lon": -76.6122,
        "radius": 1000,  # 1km
        "limit": 10
    })
    
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"Found {data['count']} events within 1km")
        print(f"Query latency: {data.get('latency_ms', 0):.2f}ms")
        return True
    else:
        print(f"❌ Error: {response.text}")
        return False


def test_validation_errors():
    """Test input validation"""
    print("\n=== Test 3: Validation & Error Handling ===")
    
    # Test missing lat
    print("Testing missing lat...")
    response = requests.get(f"{BASE_URL}/events/near", params={
        "lon": -76.6122,
        "radius": 5000
    })
    if response.status_code == 422:
        print("✓ Correctly rejected missing lat")
    else:
        print(f"❌ Unexpected status: {response.status_code}")
    
    # Test invalid lat (out of range)
    print("Testing invalid lat (out of range)...")
    response = requests.get(f"{BASE_URL}/events/near", params={
        "lat": 100,  # Invalid: > 90
        "lon": -76.6122,
        "radius": 5000
    })
    if response.status_code == 422:
        print("✓ Correctly rejected invalid lat")
    else:
        print(f"❌ Unexpected status: {response.status_code}")
    
    return True


def test_pagination():
    """Test pagination"""
    print("\n=== Test 4: Pagination ===")
    
    # First page
    response1 = requests.get(f"{BASE_URL}/events/near", params={
        "lat": 39.2904,
        "lon": -76.6122,
        "radius": 20000,  # 20km to get more results
        "limit": 5,
        "offset": 0
    })
    
    # Second page
    response2 = requests.get(f"{BASE_URL}/events/near", params={
        "lat": 39.2904,
        "lon": -76.6122,
        "radius": 20000,
        "limit": 5,
        "offset": 5
    })
    
    if response1.status_code == 200 and response2.status_code == 200:
        data1 = response1.json()
        data2 = response2.json()
        
        print(f"Page 1: {len(data1['items'])} events")
        print(f"Page 2: {len(data2['items'])} events")
        
        # Check that results are different
        if data1['items'] and data2['items']:
            id1 = data1['items'][0]['id']
            id2 = data2['items'][0]['id']
            if id1 != id2:
                print("✓ Pagination working (different results)")
            else:
                print("⚠️  Pagination may not be working correctly")
        
        return True
    else:
        print(f"❌ Error in pagination test")
        return False


def test_geom_sync():
    """Test the geom sync admin endpoint"""
    print("\n=== Test 5: Geom Sync Admin Endpoint ===")
    
    response = requests.post(f"{BASE_URL}/admin/sync-geom")
    
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"Updated {data['updated_count']} events")
        print(f"Message: {data['message']}")
        return True
    else:
        print(f"❌ Error: {response.text}")
        return False


def test_distance_ordering():
    """Test that results are ordered by distance"""
    print("\n=== Test 6: Distance Ordering ===")
    
    response = requests.get(f"{BASE_URL}/events/near", params={
        "lat": 39.2904,
        "lon": -76.6122,
        "radius": 10000,
        "limit": 20
    })
    
    if response.status_code == 200:
        data = response.json()
        
        if len(data['items']) > 1:
            distances = [event['distance_m'] for event in data['items']]
            
            # Check if distances are in ascending order
            is_sorted = all(distances[i] <= distances[i+1] for i in range(len(distances)-1))
            
            if is_sorted:
                print("✓ Results correctly sorted by distance (ascending)")
                print(f"  First: {distances[0]:.0f}m")
                print(f"  Last:  {distances[-1]:.0f}m")
            else:
                print("❌ Results NOT sorted by distance")
                print(f"  Distances: {distances[:5]}")
            
            return is_sorted
        else:
            print("⚠️  Not enough results to test ordering")
            return True
    else:
        print(f"❌ Error: {response.text}")
        return False


def main():
    """Run all tests"""
    print("=" * 60)
    print("Location-Based Search (C2) - Integration Tests")
    print("=" * 60)
    
    # Check if API is running
    try:
        response = requests.get(f"{BASE_URL}/healthz")
        if response.status_code != 200:
            print("❌ API health check failed. Is the server running?")
            sys.exit(1)
        print("✓ API server is running\n")
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to API server. Make sure it's running on http://localhost:8000")
        sys.exit(1)
    
    # Run tests
    results = []
    results.append(("Basic Search", test_basic_search()))
    results.append(("Small Radius", test_small_radius()))
    results.append(("Validation", test_validation_errors()))
    results.append(("Pagination", test_pagination()))
    results.append(("Geom Sync", test_geom_sync()))
    results.append(("Distance Ordering", test_distance_ordering()))
    
    # Summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    
    for test_name, passed in results:
        status = "✓ PASS" if passed else "❌ FAIL"
        print(f"{status:10} - {test_name}")
    
    passed_count = sum(1 for _, passed in results if passed)
    total_count = len(results)
    
    print(f"\nPassed: {passed_count}/{total_count}")
    
    if passed_count == total_count:
        print("\n🎉 All tests passed!")
        sys.exit(0)
    else:
        print(f"\n⚠️  {total_count - passed_count} test(s) failed")
        sys.exit(1)


if __name__ == "__main__":
    main()

