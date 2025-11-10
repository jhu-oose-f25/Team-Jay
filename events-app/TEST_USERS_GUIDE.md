# Test Users Guide for Follow Friends Functionality

## Overview

This guide helps you test the follow friends functionality, including viewing followed users' events, bookmarks, and attendance.

## Test Users Created

The following test users have been created:

1. **Alice** (alice_music) - Profile ID: `67699335-ebce-491a-ad5f-17c3d786c87a`
   - Interests: Music, Social
   - Follows: Bob, Charlie

2. **Bob** (bob_arts) - Profile ID: `292e9fef-ed62-482d-92dc-0c422a8bb04c`
   - Interests: Arts, Social
   - Follows: Charlie, Diana

3. **Charlie** (charlie_tech) - Profile ID: `65c6f72c-63f9-49bd-bf00-8fc265427288`
   - Interests: Tech, Music
   - Follows: None

4. **Diana** (diana_outdoors) - Profile ID: `86509c0e-2e37-459d-9139-9a3350b7ce61`
   - Interests: Outdoors, Social
   - Follows: None

5. **Eve** (eve_volunteer) - Profile ID: `736e00bb-ec0f-4435-8519-1386fb786cad`
   - Interests: Volunteering, Social
   - Follows: None

## API Endpoints

### Follow/Unfollow Users

**Follow a user:**
```bash
POST /profiles/{profile_id}/follow/{target_profile_id}
```

**Unfollow a user:**
```bash
DELETE /profiles/{profile_id}/follow/{target_profile_id}
```

**Get following list:**
```bash
GET /profiles/{profile_id}/following
```

**Get followers list:**
```bash
GET /profiles/{profile_id}/followers
```

**Check follow status:**
```bash
GET /profiles/{profile_id}/follow-status/{target_profile_id}
```

### Bookmarks

**Bookmark an event:**
```bash
POST /profiles/{profile_id}/bookmarks/{event_id}
```

**Remove a bookmark:**
```bash
DELETE /profiles/{profile_id}/bookmarks/{event_id}
```

### Attendance

**Set attendance status:**
```bash
POST /profiles/{profile_id}/attendance/{event_id}?status=interested|attending|attended
```

Status options:
- `interested` - User is interested in the event
- `attending` - User is confirmed to attend (future events)
- `attended` - User has attended the event (past events)

### View User Activity

**Get a user's own activity:**
```bash
GET /profiles/{profile_id}/activity
```

Returns:
- `bookmarked` - Events the user has bookmarked
- `interested` - Events the user is interested in
- `attending` - Events the user is attending (future)
- `attended` - Events the user has attended (past)

**Get followed users' activity:**
```bash
GET /profiles/{profile_id}/following/activity?limit=20
```

Returns aggregated activity from all users the profile is following:
- Events they're interested in
- Events they're attending
- Events they've bookmarked
- Events they've attended

## Testing Examples

### Example 1: View Alice's Activity

```bash
curl http://localhost:8000/profiles/67699335-ebce-491a-ad5f-17c3d786c87a/activity
```

### Example 2: View What Alice's Friends Are Doing

```bash
curl http://localhost:8000/profiles/67699335-ebce-491a-ad5f-17c3d786c87a/following/activity?limit=20
```

### Example 3: Bookmark an Event for Alice

```bash
# First, get an event ID
EVENT_ID=$(curl -s http://localhost:8000/events?page_size=1 | jq -r '.items[0].id')

# Bookmark it
curl -X POST http://localhost:8000/profiles/67699335-ebce-491a-ad5f-17c3d786c87a/bookmarks/$EVENT_ID
```

### Example 4: Mark Event as Interested

```bash
EVENT_ID=$(curl -s http://localhost:8000/events?page_size=1 | jq -r '.items[0].id')
curl -X POST "http://localhost:8000/profiles/67699335-ebce-491a-ad5f-17c3d786c87a/attendance/$EVENT_ID?status=interested"
```

### Example 5: Mark Event as Attending

```bash
EVENT_ID=$(curl -s http://localhost:8000/events?page_size=1 | jq -r '.items[0].id')
curl -X POST "http://localhost:8000/profiles/67699335-ebce-491a-ad5f-17c3d786c87a/attendance/$EVENT_ID?status=attending"
```

## Test Scripts

### Create Test Users

```bash
cd events-app/backend
python3 setup_test_users.py
```

This script:
1. Creates 5 test users with different interests
2. Sets up following relationships
3. Adds sample bookmarks and attendance data
4. Tests viewing followed users' activity

### Test Follow Functionality

```bash
cd events-app/backend
python3 test_follow_friends.py
```

This script tests:
- Following/unfollowing users
- Getting following/followers lists
- Checking follow status
- Error handling (self-follow, duplicate follow, etc.)

## Current Test Data

Based on the latest run:

- **Alice** has:
  - 2 bookmarked events
  - Follows: Bob, Charlie

- **Bob** has:
  - 2 events marked as "interested"
  - Follows: Charlie, Diana

- **Charlie** has:
  - 2 events marked as "attending"
  - No follows

- **Alice can see**:
  - Charlie's attending events
  - Bob's interested events
  - (Total: 4 activities from followed users)

## Next Steps

1. **Add more test data:**
   - Bookmark more events for different users
   - Mark more events as interested/attending
   - Add feedback/ratings to events

2. **Test the frontend:**
   - Create UI components to display followed users' activity
   - Show bookmarks, interested events, attending events
   - Display user profiles with their activity

3. **Test edge cases:**
   - Users with no activity
   - Users following many people
   - Users with many bookmarks/attendance records

## Notes

- All endpoints support the `X-Profile-ID` header as an alternative way to provide the profile ID
- Bookmarks and attendance are unique per user-event pair
- Attendance status can be updated (e.g., from "interested" to "attending")
- The activity endpoint aggregates data from all followed users

