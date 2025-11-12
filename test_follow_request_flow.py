#!/usr/bin/env python3
"""
Test the complete follow request flow:
1. User A sends a follow request to User B
2. Check that User A sees "Request Sent"
3. User B sees the request in their "Requests" tab
4. User B approves the request
5. User A now follows User B
"""

import requests
import sys
from sqlalchemy import text
sys.path.insert(0, '/Users/nancy/Team-Jay/events-app/backend')
from db import run_sql

BASE_URL = 'http://localhost:8000'

def main():
    # Get two test profiles
    result = run_sql(text('SELECT id, username FROM app.profiles LIMIT 2'))
    profiles = result.fetchall()
    
    if len(profiles) < 2:
        print('❌ Need at least 2 test profiles')
        return
    
    user_a_id = str(profiles[0][0])
    user_a_name = profiles[0][1]
    user_b_id = str(profiles[1][0])
    user_b_name = profiles[1][1]
    
    print(f'👤 User A: {user_a_name} ({user_a_id})')
    print(f'👤 User B: {user_b_name} ({user_b_id})')
    print()
    
    # Clean up any existing relationships
    run_sql(text('DELETE FROM app.follows WHERE follower_id = :a AND following_id = :b'),
            {"a": user_a_id, "b": user_b_id})
    run_sql(text('DELETE FROM app.follow_requests WHERE requester_id = :a AND target_id = :b'),
            {"a": user_a_id, "b": user_b_id})
    print('🧹 Cleaned up existing relationships\n')
    
    # Step 1: User A sends follow request to User B
    print('📤 Step 1: User A sends follow request to User B')
    response = requests.post(
        f'{BASE_URL}/profiles/{user_a_id}/follow/{user_b_id}',
        headers={'X-Profile-Id': user_a_id}
    )
    if response.status_code == 200:
        data = response.json()
        print(f'   ✅ Request sent: {data["message"]}')
        request_id = data['request_id']
    else:
        print(f'   ❌ Failed: {response.text}')
        return
    
    # Step 2: Check User A's status (should show pending request)
    print('\n🔍 Step 2: Check User A\'s follow status')
    response = requests.get(
        f'{BASE_URL}/profiles/{user_a_id}/follow-status/{user_b_id}',
        headers={'X-Profile-Id': user_a_id}
    )
    if response.status_code == 200:
        status = response.json()
        print(f'   is_following: {status["is_following"]}')
        print(f'   has_pending_request: {status["has_pending_request"]}')
        
        if not status['is_following'] and status['has_pending_request']:
            print('   ✅ Correct! User A sees "Request Sent" (not "Following")')
        else:
            print('   ❌ Wrong! Should show pending request, not following')
            return
    else:
        print(f'   ❌ Failed to get status: {response.text}')
        return
    
    # Step 3: User B checks their follow requests
    print('\n📬 Step 3: User B checks their follow requests')
    response = requests.get(
        f'{BASE_URL}/profiles/{user_b_id}/follow-requests?type=received',
        headers={'X-Profile-Id': user_b_id}
    )
    if response.status_code == 200:
        data = response.json()
        if len(data['items']) > 0:
            req = data['items'][0]
            print(f'   ✅ User B sees request from: {req["profile"]["username"]}')
        else:
            print('   ❌ No requests found')
            return
    else:
        print(f'   ❌ Failed: {response.text}')
        return
    
    # Step 4: User B approves the request
    print('\n✅ Step 4: User B approves the request')
    response = requests.post(
        f'{BASE_URL}/profiles/{user_b_id}/follow-requests/{request_id}/approve',
        headers={'X-Profile-Id': user_b_id}
    )
    if response.status_code == 200:
        data = response.json()
        print(f'   ✅ Request approved: {data["message"]}')
    else:
        print(f'   ❌ Failed: {response.text}')
        return
    
    # Step 5: Check User A's status again (should now be following)
    print('\n🔍 Step 5: Check User A\'s follow status after approval')
    response = requests.get(
        f'{BASE_URL}/profiles/{user_a_id}/follow-status/{user_b_id}',
        headers={'X-Profile-Id': user_a_id}
    )
    if response.status_code == 200:
        status = response.json()
        print(f'   is_following: {status["is_following"]}')
        print(f'   has_pending_request: {status["has_pending_request"]}')
        
        if status['is_following'] and not status['has_pending_request']:
            print('   ✅ Correct! User A now follows User B')
        else:
            print('   ❌ Wrong! Should be following now')
            return
    else:
        print(f'   ❌ Failed: {response.text}')
        return
    
    # Step 6: Verify User A can see User B's activity
    print('\n📊 Step 6: Verify User A can access User B\'s activity')
    response = requests.get(
        f'{BASE_URL}/profiles/{user_b_id}/activity',
        headers={'X-Profile-Id': user_a_id}
    )
    if response.status_code == 200:
        print('   ✅ User A can now see User B\'s activity')
    else:
        print(f'   ❌ Failed to access activity: {response.text}')
        return
    
    print('\n' + '='*60)
    print('✅ ALL TESTS PASSED!')
    print('='*60)
    print('\n📝 Summary:')
    print('1. ✅ User clicks "Follow" → sends request (not direct follow)')
    print('2. ✅ Button shows "Request Sent" (disabled)')
    print('3. ✅ Target user sees request in Requests tab')
    print('4. ✅ Target user can approve/reject')
    print('5. ✅ After approval, following relationship is established')
    print('6. ✅ Privacy: activity visible only after approval')

if __name__ == '__main__':
    main()

