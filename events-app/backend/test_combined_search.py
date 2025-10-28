#!/usr/bin/env python3
"""
Test script for combined search (C3).

Tests various combinations of filters:
- Text only (q)
- Location only (lat/lon/radius)
- Date range only (start/end)
- Text + Location
- Text + Date
- Location + Date
- All filters combined

Usage:
    python test_combined_search.py
"""

import requests
import sys
from datetime import datetime, timedelta

BASE_URL = "http://localhost:8000"

def test_text_only():
    """Test text search only"""
    print("\n=== Test 1: Text Search Only ===")
    
    response = requests.get(f"{BASE_URL}/events/search", params={
        "q": "music",
        "limit": 5
    })
    
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"Found {data['count']} events")
        print(f"Sort: {data['sort']}")
        print(f"Filters: {data['filters']}")
        print(f"Latency: {data.get('latency_ms', 0):.2f}ms")
        
        if data['items']:
            print(f"\nFirst result: {data['items'][0]['title']}")
            if data['items'][0].get('score'):
                print(f"Relevance score: {data['items'][0]['score']:.3f}")
        
        return True
    else:
        print(f"❌ Error: {response.text}")
        return False


def test_location_only():
    """Test location search only"""
    print("\n=== Test 2: Location Search Only ===")
    
    response = requests.get(f"{BASE_URL}/events/search", params={
        "lat": 39.3299013,
        "lon": -76.6230926,
        "radius": 5000,
        "limit": 5
    })
    
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"Found {data['count']} events within 5km")
        print(f"Sort: {data['sort']}")
        print(f"Filters: {data['filters']}")
        print(f"Latency: {data.get('latency_ms', 0):.2f}ms")
        
        if data['items']:
            print(f"\nClosest event: {data['items'][0]['title']}")
            if data['items'][0].get('distance_m'):
                dist_km = data['items'][0]['distance_m'] / 1000
                print(f"Distance: {dist_km:.2f}km")
        
        return True
    else:
        print(f"❌ Error: {response.text}")
        return False


def test_date_range_only():
    """Test date range search only"""
    print("\n=== Test 3: Date Range Search Only ===")
    
    # Search for events in next 30 days
    start = datetime.now().isoformat() + "Z"
    end = (datetime.now() + timedelta(days=30)).isoformat() + "Z"
    
    response = requests.get(f"{BASE_URL}/events/search", params={
        "start": start,
        "end": end,
        "limit": 5
    })
    
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"Found {data['count']} events in next 30 days")
        print(f"Sort: {data['sort']}")
        print(f"Filters: {data['filters']}")
        print(f"Latency: {data.get('latency_ms', 0):.2f}ms")
        
        if data['items']:
            print(f"\nFirst event: {data['items'][0]['title']}")
            print(f"Date: {data['items'][0]['start_time']}")
        
        return True
    else:
        print(f"❌ Error: {response.text}")
        return False


def test_text_plus_location():
    """Test combined text + location search"""
    print("\n=== Test 4: Text + Location ===")
    
    response = requests.get(f"{BASE_URL}/events/search", params={
        "q": "music",
        "lat": 39.3299013,
        "lon": -76.6230926,
        "radius": 10000,
        "sort": "distance",
        "limit": 5
    })
    
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"Found {data['count']} music events within 10km")
        print(f"Sort: {data['sort']}")
        print(f"Filters: {data['filters']}")
        print(f"Latency: {data.get('latency_ms', 0):.2f}ms")
        
        if data['items']:
            for i, event in enumerate(data['items'][:3], 1):
                dist_km = event.get('distance_m', 0) / 1000
                print(f"{i}. {event['title'][:50]} ({dist_km:.2f}km)")
        
        return True
    else:
        print(f"❌ Error: {response.text}")
        return False


def test_text_plus_date():
    """Test combined text + date range search"""
    print("\n=== Test 5: Text + Date Range ===")
    
    start = datetime.now().isoformat() + "Z"
    end = (datetime.now() + timedelta(days=7)).isoformat() + "Z"
    
    response = requests.get(f"{BASE_URL}/events/search", params={
        "q": "festival",
        "start": start,
        "end": end,
        "limit": 5
    })
    
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"Found {data['count']} festival events in next 7 days")
        print(f"Sort: {data['sort']}")
        print(f"Filters: {data['filters']}")
        print(f"Latency: {data.get('latency_ms', 0):.2f}ms")
        
        return True
    else:
        print(f"❌ Error: {response.text}")
        return False


def test_location_plus_date():
    """Test combined location + date range search"""
    print("\n=== Test 6: Location + Date Range ===")
    
    start = datetime.now().isoformat() + "Z"
    end = (datetime.now() + timedelta(days=14)).isoformat() + "Z"
    
    response = requests.get(f"{BASE_URL}/events/search", params={
        "lat": 39.2904,
        "lon": -76.6122,
        "radius": 3000,
        "start": start,
        "end": end,
        "limit": 5
    })
    
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"Found {data['count']} events within 3km in next 14 days")
        print(f"Sort: {data['sort']}")
        print(f"Filters: {data['filters']}")
        print(f"Latency: {data.get('latency_ms', 0):.2f}ms")
        
        return True
    else:
        print(f"❌ Error: {response.text}")
        return False


def test_all_filters():
    """Test all filters combined"""
    print("\n=== Test 7: All Filters Combined ===")
    
    start = datetime.now().isoformat() + "Z"
    end = (datetime.now() + timedelta(days=30)).isoformat() + "Z"
    
    response = requests.get(f"{BASE_URL}/events/search", params={
        "q": "music",
        "lat": 39.3299013,
        "lon": -76.6230926,
        "radius": 8000,
        "start": start,
        "end": end,
        "sort": "distance",
        "limit": 10
    })
    
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"Found {data['count']} music events within 8km in next 30 days")
        print(f"Sort: {data['sort']}")
        print(f"Filters: {data['filters']}")
        print(f"Latency: {data.get('latency_ms', 0):.2f}ms")
        
        if data['items']:
            print("\nResults:")
            for i, event in enumerate(data['items'][:5], 1):
                dist_km = event.get('distance_m', 0) / 1000
                date = datetime.fromisoformat(event['start_time'].replace('Z', '+00:00'))
                print(f"{i}. {event['title'][:50]}")
                print(f"   {dist_km:.2f}km away | {date.strftime('%b %d, %Y')}")
        
        return True
    else:
        print(f"❌ Error: {response.text}")
        return False


def test_sort_fallbacks():
    """Test sort parameter fallbacks"""
    print("\n=== Test 8: Sort Fallbacks ===")
    
    # Request distance sort without providing location (should fall back to time)
    print("Testing sort=distance without location...")
    response = requests.get(f"{BASE_URL}/events/search", params={
        "q": "music",
        "sort": "distance",
        "limit": 5
    })
    
    if response.status_code == 200:
        data = response.json()
        print(f"Requested: distance, Got: {data['sort']} (expected: time or relevance)")
        if data['sort'] in ['time', 'relevance']:
            print("✓ Fallback working correctly")
            return True
        else:
            print("⚠️  Unexpected sort value")
            return False
    else:
        print(f"❌ Error: {response.text}")
        return False


def test_formatted_address():
    """Test that formatted_address is returned"""
    print("\n=== Test 9: Formatted Address Field ===")
    
    response = requests.get(f"{BASE_URL}/events/search", params={
        "lat": 39.3299013,
        "lon": -76.6230926,
        "radius": 5000,
        "limit": 5
    })
    
    if response.status_code == 200:
        data = response.json()
        
        if data['items']:
            event = data['items'][0]
            has_address = 'formatted_address' in event
            
            print(f"Event: {event['title']}")
            print(f"Has formatted_address: {has_address}")
            
            if has_address and event['formatted_address']:
                print(f"Address: {event['formatted_address']}")
            
            # Check for lat/lon
            has_coords = event.get('lat') is not None and event.get('lon') is not None
            print(f"Has coordinates: {has_coords}")
            
            if has_coords:
                print(f"Coords: ({event['lat']}, {event['lon']})")
            
            return has_address or has_coords
        else:
            print("⚠️  No events returned")
            return True
    else:
        print(f"❌ Error: {response.text}")
        return False


def main():
    """Run all tests"""
    print("=" * 60)
    print("Combined Search (C3) - Integration Tests")
    print("=" * 60)
    
    # Check if API is running
    try:
        response = requests.get(f"{BASE_URL}/healthz")
        if response.status_code != 200:
            print("❌ API health check failed. Is the server running?")
            sys.exit(1)
        print("✓ API server is running\n")
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to API. Make sure it's running on http://localhost:8000")
        sys.exit(1)
    
    # Run tests
    results = []
    results.append(("Text Only", test_text_only()))
    results.append(("Location Only", test_location_only()))
    results.append(("Date Range Only", test_date_range_only()))
    results.append(("Text + Location", test_text_plus_location()))
    results.append(("Text + Date", test_text_plus_date()))
    results.append(("Location + Date", test_location_plus_date()))
    results.append(("All Filters", test_all_filters()))
    results.append(("Sort Fallbacks", test_sort_fallbacks()))
    results.append(("Formatted Address", test_formatted_address()))
    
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

