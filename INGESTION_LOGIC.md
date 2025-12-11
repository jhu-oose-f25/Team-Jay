# Event Ingestion Logic

## Overview

The ingestion system is a **3-stage pipeline** that collects events from multiple external sources (APIs and web scrapers), normalizes them into a unified schema, and processes them into the main events table. It uses a **Template Method pattern** with a base class that ensures consistent behavior across all sources.

---

## Architecture: 3-Stage Pipeline

```
┌─────────────────────────────────────────────────────────────┐
│                    STAGE 1: FETCH                            │
│  External Sources → Raw Data (source-specific format)       │
│  - Ticketmaster API                                          │
│  - Eventbrite API                                            │
│  - JHU Events (web scraping)                                │
│  - Baltimore City (web scraping)                             │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│                    STAGE 2: NORMALIZE                       │
│  Raw Data → Unified Schema → Staging Table                  │
│  - Extract common fields (title, date, venue, etc.)         │
│  - Map source-specific fields to unified format             │
│  - Validate required fields                                 │
│  - Optional: LLM classification (category, noise level)      │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│                    STAGE 3: PROCESS                          │
│  Staging Table → Deduplication → Events Table               │
│  - Process pending events from staging                      │
│  - Handle deduplication (if needed)                        │
│  - Insert/update main events table                         │
│  - Mark staging events as processed                         │
└─────────────────────────────────────────────────────────────┘
```

---

## Stage 1: Fetch (Source-Specific)

### BaseIngestJob Abstract Class

All ingestion jobs inherit from `BaseIngestJob`, which provides:

1. **Common Infrastructure**:
   - Job ID generation
   - Error logging
   - Job tracking in `ingest_jobs` table
   - Validation logic

2. **Template Method Pattern**:
   ```python
   def run(self) -> IngestResult:
       # 1. Log job start
       # 2. Fetch raw data (abstract method)
       # 3. Normalize each event (abstract method)
       # 4. Validate events
       # 5. Insert into staging table
       # 6. Log job completion
   ```

3. **Abstract Methods** (must be implemented by each source):
   - `get_source_name()` - Return source identifier
   - `fetch_data()` - Fetch raw events from source
   - `normalize_event()` - Convert raw event to unified schema

### Supported Sources

#### 1. Ticketmaster (`ticketmaster.py`)
- **Type**: REST API
- **Method**: `requests.get()` to Ticketmaster Discovery API v2
- **Parameters**: 
  - City: Baltimore
  - State: MD
  - Categories: music, arts, theatre, sports
  - Limit: configurable (default 50, max 200)
- **Raw Data Format**: JSON from Ticketmaster API

#### 2. Eventbrite (`eventbrite.py`)
- **Type**: REST API
- **Method**: Eventbrite API v3
- **Parameters**: Location-based search
- **Raw Data Format**: JSON from Eventbrite API

#### 3. JHU Events (`jhu_events.py`)
- **Type**: Web Scraper
- **Method**: HTTP requests + BeautifulSoup4
- **Sources**: Multiple JHU subdomains:
  - `hub.jhu.edu/events/`
  - `events.jhu.edu/`
  - `peabody.jhu.edu/events/`
  - `engineering.jhu.edu/events/`
  - `publichealth.jhu.edu/events`
- **Raw Data Format**: HTML pages parsed into event dictionaries

#### 4. Baltimore City (`baltimore_city.py`)
- **Type**: Web Scraper
- **Method**: HTTP requests + BeautifulSoup4
- **Source**: Baltimore City official events calendar
- **Raw Data Format**: HTML pages parsed into event dictionaries

---

## Stage 2: Normalize & Stage

### Normalization Process

Each source implements `normalize_event()` to convert source-specific data to a unified schema:

```python
def normalize_event(self, raw_event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Convert source-specific event to unified schema.
    
    Unified Schema Fields:
    - source: str (e.g., 'ticketmaster', 'jhu_events')
    - external_id: str (ID from source system)
    - title: str
    - description: str
    - start_at: datetime
    - end_at: datetime
    - url: str
    - venue_name: str
    - venue_address: str
    - city: str
    - state: str
    - latitude: float
    - longitude: float
    - category: str (optional, can be classified by LLM)
    - price_min: float
    - price_max: float
    - organizer_name: str
    - image_url: str
    - tags: List[str]
    - raw_data: dict (original data for debugging)
    """
```

### Validation

Events are validated before insertion:
- **Required Fields**: `title`, `start_at`, `venue_name`, `city`
- Invalid events are logged and skipped

### Optional LLM Classification

After normalization, events can be classified using LLM:
- **Category Classification**: Maps events to standard categories (Music, Arts, Tech, etc.)
- **Noise Level Classification**: Determines if event is quiet/medium/loud
- **Implementation**: `backend/classify.py` with Ollama or OpenAI

### Staging Table

Normalized events are inserted into `staging_events` table:

```sql
CREATE TABLE staging_events (
    id UUID PRIMARY KEY,
    source VARCHAR(50) NOT NULL,
    external_id VARCHAR(255),
    title VARCHAR(500) NOT NULL,
    description TEXT,
    start_at TIMESTAMPTZ NOT NULL,
    end_at TIMESTAMPTZ,
    -- ... other fields ...
    raw_data JSONB,  -- Original data for debugging
    processing_status VARCHAR(20) DEFAULT 'pending',  -- pending, processed, failed
    created_at TIMESTAMPTZ DEFAULT NOW(),
    processed_at TIMESTAMPTZ
);
```

**Key Features**:
- Stores raw data for debugging
- Tracks processing status
- Indexed for performance
- Supports multiple sources

---

## Stage 3: Process Staging → Events Table

### Processing Script

`process_staging.py` handles moving events from staging to the main `events` table:

```python
def process_all_staging_events():
    # 1. Get all pending staging events
    # 2. For each event:
    #    - Map staging fields to events table schema
    #    - Handle deduplication (if needed)
    #    - Insert/update events table
    #    - Mark staging event as processed
```

### Deduplication

The system uses **two-level deduplication**:

#### Level 1: Exact Match (During Processing)
- **Constraint**: `(provider, external_id)` unique constraint
- **Behavior**: If duplicate found, event is updated instead of inserted
- **Implementation**: PostgreSQL `ON CONFLICT DO UPDATE`

#### Level 2: Fuzzy Match (Advanced Deduplication)
- **Module**: `backend/dedupe.py`
- **Method**: Multi-factor similarity matching:
  1. **Title Similarity**: Trigram similarity (pg_trgm) - threshold 0.8
  2. **Temporal Proximity**: Events within 1 hour
  3. **Venue Proximity**: Events within 500m (geospatial)
- **Accuracy**: >90% duplicate detection
- **Usage**: Can be run separately to merge duplicates across sources

**Deduplication Functions**:
- `find_duplicate_candidates()` - Find potential duplicates
- `merge_events()` - Merge duplicate events into canonical event
- `get_canonical_event()` - Get canonical event for a given event
- `get_event_aliases()` - Get all aliases for a canonical event

**Deduplication Tables**:
- `canonical_events` - Maps events to canonical versions
- `event_aliases` - Tracks all aliases for canonical events

### Geospatial Data

PostGIS is used to compute `geom` column from `lat`/`lon`:
```sql
geom = ST_SetSRID(ST_MakePoint(lon, lat), 4326)
```

### Status Tracking

Staging events are marked as:
- `pending` - Not yet processed
- `processed` - Successfully moved to events table
- `failed` - Processing failed (with error logged)

---

## Job Execution

### CLI Runner

`run_ingest.py` provides a command-line interface:

```bash
# Run Ticketmaster ingestion
python -m backend.ingest.run_ingest --source ticketmaster --limit 50

# Dry run (no data inserted)
python -m backend.ingest.run_ingest --source ticketmaster --dry-run

# Fetch events since a date
python -m backend.ingest.run_ingest --source ticketmaster --since 2024-01-01

# List available sources
python -m backend.ingest.run_ingest --list-sources
```

### Job Registry

Sources are registered in `IngestJobRegistry`:
```python
_jobs = {
    'ticketmaster': TicketmasterIngestJob,
    'eventbrite': EventbriteIngestJob,
    'baltimore_city': BaltimoreCityScraperJob,
    'jhu_events': JHUEventsIngestJob,
}
```

### Job Tracking

Each job is logged in `ingest_jobs` table:
- Job ID (unique identifier)
- Source name
- Start/end time
- Status (running, completed, failed)
- Statistics (rows inserted, updated, failed)
- Errors list
- Parameters used

---

## Data Flow Example

### Example: Ticketmaster Ingestion

1. **Fetch**:
   ```
   Ticketmaster API → GET /discovery/v2/events.json
   → Returns JSON with 50 events
   ```

2. **Normalize**:
   ```python
   Raw Event (Ticketmaster format):
   {
     "name": "Concert at Royal Farms Arena",
     "dates": {"start": {"dateTime": "2024-03-15T19:00:00Z"}},
     "_embedded": {"venues": [{"name": "Royal Farms Arena", ...}]},
     ...
   }
   
   ↓ normalize_event()
   
   Unified Schema:
   {
     "source": "ticketmaster",
     "external_id": "tm-event-12345",
     "title": "Concert at Royal Farms Arena",
     "start_at": datetime(2024, 3, 15, 19, 0),
     "venue_name": "Royal Farms Arena",
     "city": "Baltimore",
     "state": "MD",
     ...
   }
   ```

3. **Stage**:
   ```
   INSERT INTO staging_events (...)
   → Status: 'pending'
   ```

4. **Process**:
   ```
   process_staging.py runs
   → SELECT * FROM staging_events WHERE processing_status = 'pending'
   → For each event:
     → INSERT INTO events (...) ON CONFLICT DO UPDATE
     → UPDATE staging_events SET processing_status = 'processed'
   ```

---

## Error Handling

### Per-Event Errors
- Invalid events are logged but don't stop the job
- Errors stored in `IngestResult.errors` list
- Failed events counted in `rows_failed`

### Job-Level Errors
- API failures, network errors logged
- Job marked as 'failed' in `ingest_jobs` table
- Full error traceback stored

### Staging Processing Errors
- Failed events marked as `processing_status = 'failed'`
- Can be retried later
- Error details logged

---

## Design Patterns Used

### 1. Template Method Pattern
- `BaseIngestJob.run()` defines the algorithm skeleton
- Subclasses implement source-specific steps (`fetch_data`, `normalize_event`)

### 2. Strategy Pattern
- Different sources use different strategies (API vs. scraping)
- All strategies conform to same interface

### 3. Factory Pattern
- `IngestJobRegistry` creates appropriate job class based on source name

### 4. Repository Pattern
- `db.py` abstracts database operations
- Jobs use `run_sql()` helper for database access

---

## Key Features

### 1. **Idempotency**
- Jobs can be run multiple times safely
- Duplicate events handled via `ON CONFLICT` clauses
- External IDs prevent duplicates

### 2. **Extensibility**
- Easy to add new sources by:
  1. Create new class inheriting `BaseIngestJob`
  2. Implement `fetch_data()` and `normalize_event()`
  3. Register in `IngestJobRegistry`

### 3. **Observability**
- All jobs logged in database
- Error tracking and statistics
- Raw data preserved for debugging

### 4. **Flexibility**
- Dry-run mode for testing
- Configurable limits and date filters
- Optional LLM classification

### 5. **Resilience**
- Individual event failures don't stop the job
- Staging table allows retry of failed processing
- Error logging for debugging

---

## Usage Examples

### Run All Sources
```bash
# Ticketmaster
python -m backend.ingest.run_ingest --source ticketmaster --limit 100

# Eventbrite
python -m backend.ingest.run_ingest --source eventbrite --limit 50

# JHU Events (scraping)
python -m backend.ingest.run_ingest --source jhu_events

# Baltimore City (scraping)
python -m backend.ingest.run_ingest --source baltimore_city
```

### Process Staging Events
```bash
python backend/process_staging.py
```

### Check Job Status
```sql
SELECT * FROM ingest_jobs 
ORDER BY start_time DESC 
LIMIT 10;
```

### View Pending Staging Events
```sql
SELECT source, COUNT(*) 
FROM staging_events 
WHERE processing_status = 'pending' 
GROUP BY source;
```

---

## Future Enhancements

1. **Scheduled Jobs**: Cron jobs or task queue for automatic ingestion
2. **Incremental Updates**: Only fetch new/updated events since last run
3. **Rate Limiting**: Respect API rate limits automatically
4. **Parallel Processing**: Process multiple sources concurrently
5. **Real-time Ingestion**: Webhooks or streaming for live updates
6. **Data Quality Metrics**: Track data completeness and accuracy

---

This ingestion system provides a robust, extensible foundation for collecting events from diverse sources while maintaining data quality and observability.

