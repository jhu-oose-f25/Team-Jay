# Baltimore Events App

A full-stack events discovery platform for Baltimore with AI-powered personalized recommendations.

**Tech Stack:** Next.js · Python FastAPI · PostgreSQL · LinUCB Bandit Algorithm

---

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- Node.js 18+
- PostgreSQL

### Setup & Run

```bash
# 1. Install dependencies
pip install -r requirements.txt
cd frontend && npm install && cd ..

# 2. Start the application
chmod +x start-fullstack.sh
./start-fullstack.sh

# 3. Open browser
# Frontend:  http://localhost:3000
# Backend:   http://localhost:8000
# API Docs:  http://localhost:8000/docs
```

**Stop:** Press `Ctrl+C`

---

## 📋 Development by Iteration

### **Iteration 1 — Core Feed (Baseline Event Discovery)**

**Goal:** Deliver a working feed of events that users can browse and filter.

**Features Added:**
- Database schema for Event, Venue, Organizer, Category
- Event ingestion from Ticketmaster API
- Filtering by date, category, and distance
- Basic ranking by recency/popularity
- Frontend event list with filter controls
- Event cards with title, date/time, venue, category tags
- Pagination support
- ~100 seeded events from real data source

---

### **Iteration 2 — Interests & Personalization**

**Goal:** Let users express interests and generate a tailored feed.

**Features Added:**
- Profile system with anonymous profile creation
- Interest taxonomy (Music, Arts, Tech, Social, Volunteering, Outdoors)
- User interest preferences with weights (0.0-1.0)
- Event-interest mapping and backfill
- Personalized ranking pipeline (interest overlap + recency)
- LinUCB Bandit algorithm for adaptive recommendations
- Feed explanations ("Recommended because it matches your interest in Music")
- Interest picker UI component
- Profile state management with localStorage

---

### **Iteration 3 — Feedback Loop & Multi-Source Ingestion**

**Goal:** Close the feedback loop and expand event catalog coverage.

**Features Added:**

**Feedback System:**
- Feedback API (POST/GET /feedback)
- Rating system (1-5 stars, thumbs up/down)
- Online learning: user interests update based on feedback
- LinUCB bandit state updates on feedback
- Feedback widget UI component
- Improved ranking with feedback signals

**Multi-Source Ingestion:**
- Ingestion framework with BaseIngestJob interface
- Additional data sources: JHU Events, Baltimore City scraper
- HTML scraping with BeautifulSoup
- LLM-based category classification for events
- Noise level classification (quiet/medium/loud)
- Event deduplication using trigram similarity
- Canonical event mapping with provenance tracking
- Ingestion job tracking and logging

**Search & Discovery:**
- Keyword search with trigram similarity (pg_trgm)
- Location-based search with PostGIS
- Combined filters (keyword + location + date)
- Geospatial queries within radius
- Admin endpoints for ingestion status

**Additional Features:**
- Multi-category filtering (comma-separated)
- Noise level filtering for accessibility
- Address mapping and actual venue locations
- Interactive map view for events
- Provider diversity improvements (Classic strategy default)
- Expanded candidate pool for better provider mix

---

## 🛠️ Current Features

### For Users
- **Personalized Recommendations** - AI suggests events based on your interests
- **Interest Profiles** - Select & weight preferences across 12 categories
- **Feedback System** - Rate events with 👍👎 or ⭐ (1-5 stars)
- **Adaptive Learning** - Recommendations improve as you rate more events
- **Smart Explanations** - See why each event was recommended
- **Multi-Category Filtering** - Select multiple categories at once
- **Noise Level Filtering** - Filter by quiet, medium, or loud events
- **Location Search** - Find events near you with distance filters
- **Keyword Search** - Search by event name or description

### For Administrators
- **Multi-Source Ingestion** - Ticketmaster API, JHU Events, Baltimore City
- **LLM Classification** - Auto-categorize events using Ollama/OpenAI
- **Deduplication** - Merge duplicate events across sources
- **Provenance Tracking** - Track event sources and update times
- **Ingestion Monitoring** - View ingestion job status and metrics

---

## 🔌 API Endpoints

### Profiles & Interests
- `POST /profiles` - Create user profile
- `GET /interests` - Get available interests
- `PUT /profiles/{id}/interests` - Update preferences
- `GET /profiles/{id}/interests` - Get preferences

### Events
- `GET /events` - Get personalized events
  - Query params: `profile_id`, `strategy`, `categories`, `noise_levels`, `rank_by`, `date_start`, `date_end`
- `GET /events/search` - Combined keyword + location + date search
- `GET /events/near` - Location-based search with radius

### Feedback
- `POST /feedback` - Submit rating (1-5 stars)
- `GET /feedback?profile_id=xxx` - Get feedback history

### Admin
- `GET /admin/ingest/status` - Ingestion metrics and job history

**Full API Docs:** http://localhost:8000/docs

---

## 💡 How It Works

1. **Profile Creation** → Auto-created on first visit, stored in localStorage
2. **Interest Selection** → Choose categories with weights (0.0-1.0)
3. **Get Recommendations** → Classic (dot product) or Bandit (LinUCB) algorithm
4. **Filter & Search** → By category, noise level, location, date, keywords
5. **Rate Events** → Thumbs up/down or 1-5 stars
6. **Learning Updates** → Algorithm updates interests & bandit state
7. **Better Recommendations** → Future events ranked based on feedback

---

## 🏗️ Tech Stack

**Frontend:** Next.js 15 · TypeScript · Tailwind CSS · Radix UI · React Context

**Backend:** Python 3.8+ · FastAPI · SQLAlchemy · PostgreSQL · NumPy · Uvicorn

**ML/AI:** LinUCB Contextual Bandit · Ollama LLM · Online Learning · Vector Embeddings

**Data Sources:** Ticketmaster API · JHU Events · Baltimore City · BeautifulSoup Scraping

**Search:** PostgreSQL pg_trgm · PostGIS · Trigram Similarity

---

## 👥 Team

Built by **Team Jay** for OOSE Fall 2024

---

## 📝 License

MIT License
