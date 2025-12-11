# Filtering and Search Features

## Overview

The Baltimore Events App provides **comprehensive filtering and search capabilities** that allow users to find events based on multiple criteria. The system supports both **client-side filtering** (via UI components) and **server-side filtering** (via API endpoints) for optimal performance.

---

## Architecture

### Frontend Components

1. **SearchBar** (`search-bar.tsx`): Keyword search input
2. **FilterBar** (`filter-bar.tsx`): Multi-criteria filter controls
3. **SearchContext** (`search-context.tsx`): Global search state management

### Backend API Endpoints

1. **`GET /events`**: Main events endpoint with comprehensive filtering
2. **`GET /events/search`**: Combined search (text + location + date)
3. **`GET /events/near`**: Location-based search with radius

---

## Search Features

### 1. Keyword Search

**Frontend**: `SearchBar` component with text input

**Backend**: Full-text search across multiple fields:
- Event title
- Event description
- Venue name
- Organizer name
- City name

**Implementation**:
```python
# Backend uses ILIKE for case-insensitive pattern matching
WHERE (
    e.title ILIKE :search_term OR 
    e.description ILIKE :search_term OR 
    e.venue_name ILIKE :search_term OR 
    e.organizer_name ILIKE :search_term OR 
    e.city ILIKE :search_term
)
```

**Advanced Search** (`/events/search`):
- Uses PostgreSQL **trigram similarity** (`pg_trgm` extension)
- Ranks results by relevance score
- More accurate than simple pattern matching

```sql
-- Trigram similarity for better matching
similarity(e.title, :q_text) > 0.3
ORDER BY similarity(e.title, :q_text) DESC
```

**Example**:
- Search: "jazz concert"
- Matches: "Jazz Night at the Museum", "Concert: Jazz Ensemble", etc.

---

## Filter Features

### 1. Date Filters

**Options**:
- **Today**: Events happening today
- **This Weekend**: Events from Friday to Sunday
- **Next 7 Days**: Events in the next week
- **All**: No date restriction

**Backend Implementation**:
```python
# Date range filtering
if date_start:
    WHERE e.end_at >= :date_start
if date_end:
    WHERE e.start_at <= :date_end
```

**Custom Date Ranges**:
- Can specify exact `date_start` and `date_end` timestamps
- Supports ISO 8601 format

---

### 2. Category Filters

**Available Categories**:
- Music
- Arts & Theatre
- Social
- Sports
- Academic
- Film
- Tech
- Volunteering
- Outdoors
- Food
- Other

**Features**:
- **Multi-select**: Can select multiple categories
- **Visual badges**: Color-coded category tags
- **Backend**: Uses `ILIKE` pattern matching on category names

**Implementation**:
```python
# Multiple categories (OR logic)
WHERE (
    c.name ILIKE :cat0 OR 
    c.name ILIKE :cat1 OR 
    ...
)
```

---

### 3. Noise Level Filters

**Options**:
- **Quiet**: Library events, lectures, quiet gatherings
- **Medium**: Moderate noise levels
- **Loud**: Concerts, parties, loud events

**Features**:
- Multi-select support
- LLM-classified during ingestion
- Helps users find events matching their preference

**Backend**:
```python
WHERE e.noise_level IN (:noise1, :noise2, ...)
```

---

### 4. Group Type Filters

**Options**:
- **Big Group**: Large gatherings, festivals
- **Small Group**: Intimate events
- **Family**: Family-friendly events
- **Date Night**: Romantic events
- **Solo**: Suitable for solo attendance

**Features**:
- Multi-select support
- LLM-classified during ingestion
- Helps users find events for their social context

**Backend**:
```python
WHERE e.group_type IN (:type1, :type2, ...)
```

---

### 5. Distance Filters

**Options**:
- **All distances**: No restriction
- **Within 5 mi**: Very close events
- **Within 10 mi**: Nearby events
- **Within 25 mi**: Regional events
- **Within 50 mi**: Extended area

**Implementation**:
- Uses **Haversine formula** for distance calculation
- Calculates distance from user's location (lat/lon)
- Falls back to city-based estimates if coordinates unavailable

**Distance Calculation**:
```sql
-- Haversine formula (in miles)
6371 * acos(
    cos(radians(:lat)) * cos(radians(e.lat)) *
    cos(radians(e.lon) - radians(:lon)) +
    sin(radians(:lat)) * sin(radians(e.lat))
) * 0.621371 AS distance_mi
```

**City Fallbacks**:
- Baltimore: 0.5 mi
- Towson: 5.2 mi
- Columbia: 12.1 mi
- Annapolis: 25.8 mi
- Washington: 35.2 mi

---

### 6. Sorting/Ranking Options

**Available Options**:

1. **Recommended** (default):
   - AI-powered personalized ranking
   - Uses Bandit algorithm (LinUCB) or Classic scoring
   - Considers user interests, feedback, and recency

2. **Date (Earliest First)**:
   - Events starting soon first
   - `ORDER BY e.start_at ASC`

3. **Date (Latest First)**:
   - Events starting later first
   - `ORDER BY e.start_at DESC`

4. **Distance (Closest First)**:
   - Nearby events first
   - `ORDER BY distance_mi ASC`

5. **Name (A-Z)**:
   - Alphabetical order
   - `ORDER BY e.title ASC`

6. **Name (Z-A)**:
   - Reverse alphabetical
   - `ORDER BY e.title DESC`

**Implementation**:
- Non-score sorting: Database handles ordering (fast)
- Score-based sorting: Pulls candidate pool, computes scores in-memory, then paginates

---

### 7. Special Filters

#### Bookmarked Only
- Shows only events the user has bookmarked
- Requires `profile_id`
- Uses `INNER JOIN bookmarks` table

#### Friends Only
- Shows only events where friends have activity (bookmarked, interested, attending)
- Requires `profile_id`
- Includes friend activity information in response

---

## Combined Search Endpoint

### `/events/search` - Advanced Search

**Features**:
- Combines text search, location search, and date filters
- Auto-selects optimal sort order based on active filters
- Uses trigram similarity for better text matching

**Parameters**:
- `q`: Search query (min 2 chars)
- `lat`, `lon`, `radius`: Location-based search
- `start`, `end`: Date range
- `sort`: `relevance`, `distance`, or `time`
- `limit`, `offset`: Pagination

**Auto-Sort Logic**:
```python
if sort is None:
    if use_text:
        sort = "relevance"  # Text search active
    elif use_geo:
        sort = "distance"   # Location search active
    else:
        sort = "time"       # Default: soonest first
```

**Example**:
```
GET /events/search?q=jazz&lat=39.33&lon=-76.62&radius=5000&sort=relevance
```

---

## Location-Based Search

### `/events/near` - Geospatial Search

**Features**:
- Uses **PostGIS** for efficient geospatial queries
- Finds events within a radius of a point
- Returns distance for each event

**Implementation**:
```sql
-- PostGIS spatial query
WHERE ST_DWithin(
    e.geom::geography,
    ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography,
    :radius_m
)
ORDER BY ST_Distance(
    e.geom::geography,
    ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography
)
```

**Example**:
```
GET /events/near?lat=39.33&lon=-76.62&radius=5000
```

---

## User Interface

### FilterBar Component

**Desktop Layout**:
- Grid of filter controls (4 columns)
- Active filter badges displayed below
- Clear filters button

**Mobile Layout**:
- Sheet/drawer for filters
- Filter count badge on trigger button
- Same functionality as desktop

**Features**:
- Real-time filter updates
- Visual feedback for active filters
- Color-coded badges for different filter types
- Responsive design

### SearchBar Component

**Features**:
- Search icon
- Placeholder text
- Optional "Use my location" button
- Real-time search as user types

---

## Filter State Management

### SearchContext

Global React Context for search state:
```typescript
interface SearchContextType {
  search: string;
  setSearch: (search: string) => void;
}
```

### Filter State

Filter state is managed in the parent component (e.g., `page.tsx`):
```typescript
interface FilterState {
  datePreset?: "Today" | "This Weekend" | "Next 7 Days" | "All";
  categories?: Category[];
  noiseLevels?: NoiseLevel[];
  groupTypes?: GroupType[];
  distance?: 5 | 10 | 25 | 50;
  rankBy?: "score" | "date_asc" | "date_desc" | "distance" | "title_asc" | "title_desc";
  bookmarkedOnly?: boolean;
  friendsOnly?: boolean;
}
```

---

## API Request Flow

### Example: Filtered Event Request

1. **User selects filters**:
   - Categories: Music, Arts
   - Date: Next 7 Days
   - Distance: Within 10 mi
   - Sort: Recommended

2. **Frontend builds API request**:
   ```typescript
   GET /events?
     categories=Music,Arts&
     date_start=2024-01-15T00:00:00Z&
     date_end=2024-01-22T23:59:59Z&
     lat=39.33&
     lon=-76.62&
     rank_by=score&
     profile_id=xxx
   ```

3. **Backend processes filters**:
   - Parses filter parameters
   - Builds SQL WHERE conditions
   - Applies ranking algorithm
   - Returns paginated results

4. **Frontend displays results**:
   - Renders event cards
   - Shows active filter badges
   - Updates pagination

---

## Performance Optimizations

### Database Indexes

1. **Text Search**:
   - Trigram indexes on `title` and `description`
   - GIN indexes for fast similarity matching

2. **Geospatial**:
   - GIST index on `geom` column (PostGIS)
   - Enables fast distance queries

3. **Date Filtering**:
   - Index on `start_at` column
   - Partial index for future events

4. **Category Filtering**:
   - Index on category relationships
   - Optimized JOINs

### Query Optimization

- **Non-score sorting**: Database handles ordering (no in-memory processing)
- **Score-based sorting**: Pulls candidate pool first, then computes scores
- **Pagination**: Always uses LIMIT/OFFSET to avoid loading all events
- **Conditional JOINs**: Only joins tables when filters require them

---

## Filter Combinations

### Supported Combinations

All filters can be combined:
- ✅ Date + Category + Distance
- ✅ Keyword + Location + Date
- ✅ Noise Level + Group Type + Category
- ✅ Bookmarked + Friends + Category
- ✅ Any combination of above

### Filter Logic

- **Categories**: OR logic (events matching ANY selected category)
- **Noise Levels**: OR logic (events matching ANY selected level)
- **Group Types**: OR logic (events matching ANY selected type)
- **All filters**: AND logic (all conditions must match)

---

## Examples

### Example 1: Find Jazz Concerts This Weekend

**Filters**:
- Category: Music
- Date: This Weekend
- Sort: Date (Earliest First)

**API Request**:
```
GET /events?
  categories=Music&
  date_start=2024-01-19T00:00:00Z&
  date_end=2024-01-21T23:59:59Z&
  rank_by=date_asc
```

### Example 2: Search for Tech Events Near Me

**Filters**:
- Keyword: "tech"
- Category: Tech
- Distance: Within 10 mi
- Sort: Distance

**API Request**:
```
GET /events/search?
  q=tech&
  categories=Tech&
  lat=39.33&
  lon=-76.62&
  radius=16093&
  sort=distance
```

### Example 3: Quiet Family Events Next Week

**Filters**:
- Noise Level: Quiet
- Group Type: Family
- Date: Next 7 Days
- Sort: Recommended

**API Request**:
```
GET /events?
  noise_levels=quiet&
  group_types=family&
  date_start=2024-01-15T00:00:00Z&
  date_end=2024-01-22T23:59:59Z&
  rank_by=score&
  profile_id=xxx
```

---

## Best Practices

### For Users

1. **Start broad, then narrow**: Begin with few filters, add more as needed
2. **Use keyword search**: Great for finding specific events
3. **Combine filters**: Use multiple filters together for precise results
4. **Try different sorts**: Different sorting can reveal different events

### For Developers

1. **Use indexes**: Ensure database indexes exist for filtered columns
2. **Pagination**: Always paginate results to avoid loading too much data
3. **Conditional queries**: Only include JOINs when filters require them
4. **Cache common queries**: Consider caching frequently used filter combinations

---

## Future Enhancements

1. **Saved Filters**: Allow users to save favorite filter combinations
2. **Filter Suggestions**: Suggest filters based on user behavior
3. **Advanced Text Search**: Full-text search with stemming and synonyms
4. **Map View**: Visual map showing filtered events
5. **Filter History**: Remember recently used filters
6. **Smart Defaults**: Auto-apply filters based on user preferences

---

This filtering and search system provides a powerful, flexible way for users to discover events that match their interests, location, and preferences.

