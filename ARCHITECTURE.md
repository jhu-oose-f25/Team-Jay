# Baltimore Events App - Architecture & Technology Stack

## Overview

The Baltimore Events App is a **full-stack web application** for discovering and managing local events. It uses a modern **3-tier architecture** with a React/Next.js frontend, Python/FastAPI backend, and PostgreSQL database.

---

## Technology Stack

### Frontend
- **Framework**: Next.js 15.5.4 (React 19.1.0)
- **Language**: TypeScript
- **Styling**: Tailwind CSS 4
- **UI Components**: Radix UI (headless, accessible components)
- **State Management**: React Context API (`ProfileContext`, `SearchContext`)
- **Maps**: Leaflet + React Leaflet
- **Authentication**: Firebase (Email/Password, OAuth)
- **Testing**: Jest + React Testing Library
- **Build Tool**: Next.js built-in (with Turbopack)

### Backend
- **Framework**: FastAPI (Python web framework)
- **Language**: Python 3.8+
- **Database ORM**: SQLAlchemy 2.x
- **Database Driver**: psycopg2-binary (PostgreSQL)
- **HTTP Client**: httpx (async), requests (sync)
- **Data Processing**: NumPy
- **Web Scraping**: BeautifulSoup4 + lxml
- **LLM Integration**: Ollama / OpenAI (for event classification)
- **Testing**: pytest
- **Server**: Uvicorn (ASGI) / Gunicorn (production)

### Database
- **Database**: PostgreSQL (via Supabase)
- **Extensions**: 
  - PostGIS (geospatial queries)
  - pg_trgm (trigram search for fuzzy text matching)
- **Connection Pooling**: SQLAlchemy connection pool (optimized for Supabase)

### Infrastructure & Deployment
- **Hosting**: Heroku
- **Database Hosting**: Supabase (managed PostgreSQL)
- **Environment Management**: `.env` files, Heroku config vars
- **Version Control**: Git

### External Services
- **Event APIs**: Ticketmaster, Eventbrite
- **Web Scraping**: Baltimore City events, JHU events
- **Authentication**: Firebase Authentication
- **Notifications**: Browser Notifications API, Email (SMTP)

---

## Project Structure

```
events-app/
├── backend/                 # Python FastAPI backend
│   ├── api.py              # Main API routes and endpoints
│   ├── db.py               # Database connection and SQL helpers
│   ├── bandit.py           # LinUCB recommendation algorithm
│   ├── classify.py          # LLM-based event classification
│   ├── dedupe.py           # Event deduplication logic
│   ├── category_mapper.py  # Category mapping utilities
│   ├── ingest/             # Data ingestion modules
│   │   ├── base.py         # Base ingestion job interface
│   │   ├── ticketmaster.py # Ticketmaster API integration
│   │   ├── eventbrite.py   # Eventbrite API integration
│   │   ├── baltimore_city.py # Web scraper for Baltimore City
│   │   ├── jhu_events.py  # Web scraper for JHU events
│   │   └── run_ingest.py   # Ingestion job runner
│   ├── migrations/         # SQL migration files
│   │   ├── 001_*.sql      # User profiles and interests
│   │   ├── 002_*.sql      # Bandit state table
│   │   ├── 005_*.sql      # Deduplication tables
│   │   ├── 006_*.sql      # Search features (trigram)
│   │   ├── 009_*.sql      # PostGIS extension
│   │   └── ...            # Other migrations
│   └── tests/              # Backend test suite
│       ├── test_profiles_api.py
│       ├── test_edge_cases.py
│       ├── test_search.py
│       └── ...
│
├── frontend/                # Next.js React frontend
│   ├── src/
│   │   ├── app/            # Next.js App Router pages
│   │   │   ├── page.tsx    # Home page (events feed)
│   │   │   ├── login/      # Authentication pages
│   │   │   ├── signup/
│   │   │   ├── profile/    # User profile pages
│   │   │   │   ├── collections/
│   │   │   │   ├── future-events/
│   │   │   │   └── friends/
│   │   │   └── user/[id]/  # Public user profiles
│   │   ├── components/      # React components
│   │   │   ├── event-card.tsx      # Event display card
│   │   │   ├── filter-bar.tsx     # Event filters
│   │   │   ├── interests-picker.tsx # Interest selection
│   │   │   ├── search-bar.tsx      # Keyword search
│   │   │   ├── events-map.tsx      # Map view
│   │   │   ├── reminder-dialog.tsx # Reminder settings
│   │   │   ├── ui/         # Reusable UI components (Radix UI)
│   │   │   └── __tests__/  # Component tests
│   │   ├── contexts/       # React Context providers
│   │   │   ├── profile-context.tsx  # User profile state
│   │   │   └── search-context.tsx  # Search/filter state
│   │   ├── lib/            # Utility functions
│   │   │   ├── constants.ts        # Shared constants
│   │   │   ├── firebase.ts         # Firebase config
│   │   │   ├── api.ts              # API client functions
│   │   │   └── auth-session.ts     # Session management
│   │   └── types/          # TypeScript type definitions
│   │       └── event.ts
│   ├── package.json        # Frontend dependencies
│   ├── jest.config.js     # Jest test configuration
│   └── next.config.ts     # Next.js configuration
│
├── requirements.txt        # Python dependencies
├── Procfile              # Heroku process configuration
├── env.example           # Environment variable template
└── README.md             # Project documentation
```

---

## Architecture Patterns

### 1. **3-Tier Architecture**
```
┌─────────────────┐
│   Frontend      │  Next.js/React (Client-side)
│   (Browser)     │
└────────┬────────┘
         │ HTTP/REST API
┌────────▼────────┐
│   Backend       │  FastAPI (Server)
│   (API Layer)   │
└────────┬────────┘
         │ SQL
┌────────▼────────┐
│   Database      │  PostgreSQL (Supabase)
│   (Data Layer)  │
└─────────────────┘
```

### 2. **API-First Design**
- Backend exposes RESTful API endpoints
- Frontend consumes API via HTTP requests
- Clear separation of concerns
- API documented with OpenAPI/Swagger (`/docs` endpoint)

### 3. **Component-Based Frontend**
- React functional components with hooks
- Reusable UI components (Radix UI)
- Context API for global state (profile, search)
- Server-side rendering (SSR) with Next.js App Router

### 4. **Database Schema Organization**
- **Schema**: `app` schema (separate from `public`)
- **Tables**: 
  - `profiles` - User accounts
  - `interests` - Interest categories
  - `user_interests` - User preferences
  - `events` - Event listings
  - `event_interests` - Event categorization
  - `feedback` - User ratings
  - `bandit_state` - Recommendation algorithm state
  - `reminders` - Event reminders
  - `follows` - Social connections
  - `bookmarks`, `attending`, `attended` - User event collections

### 5. **Data Ingestion Pipeline**
```
External Sources → Ingest Jobs → Staging Table → Deduplication → Events Table
     (APIs/Web)      (Python)      (staging)      (dedupe.py)    (app.events)
```

### 6. **Recommendation System**
- **Classic Algorithm**: Dot product of interest vectors
- **Bandit Algorithm**: LinUCB (contextual bandit) for personalized ranking
- **Feature Engineering**: 8-dimensional feature vectors (6 interests + recency + distance)
- **Learning**: Online updates based on user feedback

---

## Key Design Patterns

### Backend Patterns

1. **Repository Pattern**: `db.py` provides database abstraction
2. **Strategy Pattern**: Multiple ranking strategies (classic, bandit)
3. **Factory Pattern**: Ingestion job factory (`BaseIngestJob`)
4. **Template Method**: Base ingestion job with subclass implementations

### Frontend Patterns

1. **Provider Pattern**: Context providers for global state
2. **Container/Presentational**: Separating logic from presentation
3. **Custom Hooks**: Reusable stateful logic (`useProfile`, `useSearch`)
4. **Compound Components**: Radix UI component composition

---

## Data Flow Examples

### 1. User Login Flow
```
User → Login Page → Firebase Auth → Backend /auth/firebase → 
Create/Get Profile → Store in Context → Redirect to Home
```

### 2. Event Recommendation Flow
```
User → Home Page → GET /events?profile_id=xxx → 
Backend: Load Interests → Calculate Scores → 
Rank Events → Return JSON → Frontend: Render Cards
```

### 3. Feedback Learning Flow
```
User → Rate Event → POST /feedback → 
Backend: Update user_interests → Update bandit_state → 
Return Success → Frontend: Refresh Recommendations
```

### 4. Event Ingestion Flow
```
Scheduled Job → Run Ingest → Fetch from API/Scrape → 
Normalize Data → Insert to Staging → Deduplicate → 
Merge to Events Table → Update Event Interests
```

---

## Security Features

1. **Environment Variables**: Sensitive data (DB credentials, API keys) stored in env vars
2. **Firebase Authentication**: Secure token-based auth
3. **CORS Configuration**: Configurable allowed origins
4. **SQL Injection Prevention**: Parameterized queries via SQLAlchemy
5. **Input Validation**: Pydantic models for request validation
6. **Session Management**: Auto-logout after inactivity (3 days)

---

## Performance Optimizations

1. **Database Indexing**: 
   - Trigram indexes for text search
   - GIST indexes for geospatial queries
   - Partial indexes for date-based queries

2. **Connection Pooling**: SQLAlchemy pool (optimized for Supabase limits)

3. **Frontend Optimization**:
   - Next.js SSR/SSG
   - Code splitting
   - Image optimization

4. **Caching**: Browser caching for static assets

---

## Testing Strategy

### Backend Tests
- **Unit Tests**: Individual functions/modules
- **Integration Tests**: API endpoints with test database
- **Edge Case Tests**: Boundary conditions, error handling

### Frontend Tests
- **Component Tests**: Jest + React Testing Library
- **Integration Tests**: User flows with mocked API
- **E2E Tests**: (Future) Full user journeys

---

## Deployment Architecture

### Production (Heroku)
```
┌─────────────────────────────────────┐
│         Heroku Dyno                │
│  ┌──────────────┐  ┌─────────────┐│
│  │   Frontend   │  │   Backend    ││
│  │  (Next.js)   │  │  (FastAPI)   ││
│  └──────┬───────┘  └──────┬───────┘│
└─────────┼─────────────────┼────────┘
          │                 │
          │                 │
┌─────────▼─────────────────▼────────┐
│      Supabase PostgreSQL          │
│      (Managed Database)            │
└────────────────────────────────────┘
```

### Environment Variables
- **Backend**: `DATABASE_URL`, `FIREBASE_PROJECT_ID`, `FIREBASE_API_KEY`, API keys
- **Frontend**: `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_FIREBASE_*` variables

---

## Development Workflow

1. **Local Development**:
   ```bash
   ./start-fullstack.sh  # Starts both frontend and backend
   ```

2. **Backend Development**:
   ```bash
   cd backend
   python api.py  # Runs FastAPI dev server
   ```

3. **Frontend Development**:
   ```bash
   cd frontend
   npm run dev  # Runs Next.js dev server
   ```

4. **Database Migrations**:
   ```bash
   python backend/run_migration.py  # Apply migrations
   ```

5. **Testing**:
   ```bash
   # Backend
   pytest backend/tests/
   
   # Frontend
   cd frontend && npm test
   ```

---

## Key Libraries & Frameworks

### Backend
- **FastAPI**: Modern, fast web framework with automatic API docs
- **SQLAlchemy**: ORM for database operations
- **Pydantic**: Data validation using Python type annotations
- **NumPy**: Numerical computations for recommendation algorithm

### Frontend
- **Next.js**: React framework with SSR, routing, and optimizations
- **Radix UI**: Accessible, unstyled component primitives
- **Tailwind CSS**: Utility-first CSS framework
- **Firebase**: Authentication and user management
- **Leaflet**: Interactive maps

---

## Future Considerations

- **Caching Layer**: Redis for API response caching
- **Message Queue**: For async tasks (email notifications, ingestion)
- **CDN**: For static assets
- **Monitoring**: Application performance monitoring (APM)
- **Logging**: Centralized logging service
- **CI/CD**: Automated testing and deployment pipelines

---

This architecture supports scalability, maintainability, and separation of concerns while providing a modern user experience.

