"""
C1: Tests for keyword search endpoint with trigram similarity
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api import app
from fastapi.testclient import TestClient
from db import run_sql
from sqlalchemy import text
import pytest

client = TestClient(app)


def test_c1_health_check():
    """C0: Verify health endpoint works with DB check"""
    print("\n[C0] Testing GET /healthz...")
    response = client.get("/healthz")
    print(f"  Status: {response.status_code}")
    data = response.json()
    print(f"  Response: {data}")
    
    assert response.status_code == 200
    assert data["ok"] is True
    assert "db" in data
    assert "db_latency_ms" in data
    print(f"  Health check passed - DB latency: {data['db_latency_ms']}ms")


def test_c1_search_minimum_length():
    """C1: Query must be at least 2 characters"""
    print("\n[C1] Testing minimum query length validation...")
    
    # Test with 1 character (should fail)
    response = client.get("/events/search?q=a")
    print(f"  Single char status: {response.status_code}")
    assert response.status_code == 422  # FastAPI validation error
    
    # Test with 2 characters (should succeed)
    response = client.get("/events/search?q=ab")
    print(f"  Two chars status: {response.status_code}")
    assert response.status_code == 200
    print("  Minimum length validation works correctly")


def test_c1_search_baltimore():
    """C1: Search for 'baltimore' returns relevant results ranked by score"""
    print("\n[C1] Testing search for 'baltimore'...")
    
    response = client.get("/events/search?q=baltimore&limit=10")
    print(f"  Status: {response.status_code}")
    
    assert response.status_code == 200
    data = response.json()
    
    print(f"  Found: {data['count']} results")
    print(f"  Query: {data['query']}")
    print(f"  Latency: {data['latency_ms']}ms")
    
    assert "items" in data
    assert "count" in data
    assert "latency_ms" in data
    assert data["query"] == "baltimore"
    
    # Check that results are ordered by score (descending)
    if data["count"] > 1:
        scores = [item["score"] for item in data["items"]]
        print(f"  Scores: {scores[:5]}")  # Show first 5 scores
        
        # Verify scores are in descending order (or tied)
        for i in range(len(scores) - 1):
            assert scores[i] >= scores[i + 1], "Scores should be in descending order"
        
        print("  Results properly ranked by similarity score")
    
    # Show top 3 results for manual inspection
    if data["items"]:
        print("\n  Top results:")
        for i, item in enumerate(data["items"][:3], 1):
            print(f"    {i}. {item['title'][:50]}... (score: {item['score']:.3f})")


def test_c1_search_with_pagination():
    """C1: Test pagination parameters"""
    print("\n[C1] Testing pagination...")
    
    # Get first page
    response1 = client.get("/events/search?q=event&limit=5&offset=0")
    assert response1.status_code == 200
    data1 = response1.json()
    print(f"  Page 1: {data1['count']} results")
    
    # Get second page
    response2 = client.get("/events/search?q=event&limit=5&offset=5")
    assert response2.status_code == 200
    data2 = response2.json()
    print(f"  Page 2: {data2['count']} results")
    
    # Verify items are different (if there are enough results)
    if data1["count"] > 0 and data2["count"] > 0:
        ids1 = {item["id"] for item in data1["items"]}
        ids2 = {item["id"] for item in data2["items"]}
        assert ids1.isdisjoint(ids2), "Different pages should return different results"
        print("  Pagination works correctly")


def test_c1_search_stable_sort():
    """C1: Results with same score should be ordered by start_time"""
    print("\n[C1] Testing stable sort by start_time...")
    
    response = client.get("/events/search?q=concert&limit=20")
    assert response.status_code == 200
    data = response.json()
    
    if data["count"] > 1:
        items = data["items"]
        
        # Group by score and check time ordering within each group
        from itertools import groupby
        for score, group in groupby(items, key=lambda x: round(x["score"], 4)):
            group_items = list(group)
            if len(group_items) > 1:
                times = [item["start_time"] for item in group_items]
                # Verify ascending time order within same score
                for i in range(len(times) - 1):
                    assert times[i] <= times[i + 1], \
                        f"Events with same score should be ordered by start_time"
        
        print("  Stable sort by start_time verified")
    else:
        print("  Not enough results to verify stable sort")


def test_c1_search_response_format():
    """C1: Verify response includes required fields"""
    print("\n[C1] Testing response format...")
    
    response = client.get("/events/search?q=music")
    assert response.status_code == 200
    data = response.json()
    
    # Check top-level response fields
    required_top_fields = ["items", "count", "query", "latency_ms"]
    for field in required_top_fields:
        assert field in data, f"Response should include '{field}'"
    
    # Check item fields if results exist
    if data["items"]:
        item = data["items"][0]
        required_item_fields = ["id", "title", "description", "start_time", 
                               "venue", "score"]
        for field in required_item_fields:
            assert field in item, f"Item should include '{field}'"
        
        print(f"  Response format correct")
        print(f"  Sample item fields: {list(item.keys())}")


def test_c1_search_case_insensitive():
    """C1: Search should be case-insensitive"""
    print("\n[C1] Testing case-insensitive search...")
    
    response1 = client.get("/events/search?q=BALTIMORE&limit=10")
    response2 = client.get("/events/search?q=baltimore&limit=10")
    response3 = client.get("/events/search?q=Baltimore&limit=10")
    
    assert response1.status_code == 200
    assert response2.status_code == 200
    assert response3.status_code == 200
    
    # Results should be similar (same count or very close)
    count1 = response1.json()["count"]
    count2 = response2.json()["count"]
    count3 = response3.json()["count"]
    
    print(f"  BALTIMORE: {count1} results")
    print(f"  baltimore: {count2} results")
    print(f"  Baltimore: {count3} results")
    
    # All should return the same results
    assert count1 == count2 == count3, "Case-insensitive search should return same results"
    print("  Case-insensitive search works correctly")


def test_c1_search_limit_validation():
    """C1: Limit should be capped at 100"""
    print("\n[C1] Testing limit validation...")
    
    # Test with limit > 100 (should be rejected by validation)
    response = client.get("/events/search?q=test&limit=200")
    print(f"  Limit 200 status: {response.status_code}")
    assert response.status_code == 422  # FastAPI validation error
    
    # Test with valid limit
    response = client.get("/events/search?q=test&limit=50")
    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) <= 50
    print("  Limit validation works correctly")


def test_c1_performance():
    """C1: Search should complete in reasonable time"""
    print("\n[C1] Testing search performance...")
    
    response = client.get("/events/search?q=baltimore&limit=20")
    assert response.status_code == 200
    data = response.json()
    
    latency_ms = data["latency_ms"]
    print(f"  Latency: {latency_ms}ms")
    
    # Should complete in under 500ms (adjust based on requirements)
    assert latency_ms < 500, f"Search should complete quickly, got {latency_ms}ms"
    print("  Performance acceptable")


if __name__ == "__main__":
    print("="*60)
    print("C1: KEYWORD SEARCH TESTS")
    print("="*60)
    
    # Run tests
    test_c1_health_check()
    test_c1_search_minimum_length()
    test_c1_search_baltimore()
    test_c1_search_with_pagination()
    test_c1_search_stable_sort()
    test_c1_search_response_format()
    test_c1_search_case_insensitive()
    test_c1_search_limit_validation()
    test_c1_performance()
    
    print("\n" + "="*60)
    print("✓ ALL C1 TESTS PASSED")
    print("="*60)

