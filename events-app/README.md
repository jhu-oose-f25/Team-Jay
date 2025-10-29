# Baltimore Events App

A full-stack events discovery platform for Baltimore with AI-powered personalized recommendations.

**Tech Stack:** Next.js · Python FastAPI · PostgreSQL · LinUCB Bandit Algorithm

---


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

### **Iteration 1 — Core Feed**

**User Stories:**
- ✅ Browse events from real data sources
- ✅ Filter events by date, category, and distance

**Testable Features:**
- Event feed displays 100+ events from Ticketmaster
- Date filters: Today, This Weekend, Next 7 Days
- Category filter: Music, Arts, Sports, Theatre, etc.
- Distance filter: 5, 10, 25, 50 miles
- Pagination ("Load More" button)

---

### **Iteration 2 — Personalization**

**User Stories:**
- ✅ Indicate interests to get matched with accurate events
- ✅ Get personalized recommendations based on preferences
- ✅ See explanations for why events are recommended

**Testable Features:**
- Interest picker modal on first visit (6 categories with weight sliders)
- Personalized event feed changes based on selected interests
- "Why recommended?" explanations on event cards
- Profile persists across browser sessions

---

### **Iteration 3 — Multi-Source & Advanced Filtering**

**User Stories:**
- ✅ Provide feedback on events to improve recommendations
- ✅ Source events from diverse sources (APIs + scraping)
- ✅ Search events by keyword or location
- ✅ Filter by anticipated noise level

**Testable Features:**
- **Feedback System:** Rate events 1-5 stars, recommendations improve over time
- **Multi-Source Events:** Ticketmaster, JHU Events, Baltimore City (150+ total events)
- **Smart Categories:** JHU music events show as "Music", film screenings as "Film" (AI-classified)
- **Keyword Search:** Search bar finds events by title/description
- **Location Search:** Find events within a radius
- **Multi-Category Filter:** Select multiple categories at once (e.g., Music + Arts)
- **Noise Level Filter:** Filter by quiet/medium/loud events
- **Event Map:** Interactive map view shows event locations



## 🛠️ Current Features

### For Users

- **Personalized Recommendations** - AI suggests events based on your interests
- **Interest Profiles** - Select & weight preferences across 12 categories
- **Feedback System** - Rate events with (1-5 stars)
- **Adaptive Learning** - Recommendations improve as you rate more events
- **Smart Explanations** - See why each event was recommended
- **Multi-Category Filtering** - Select multiple categories at once
- **Noise Level Filtering** - Filter by quiet, medium, or loud events
- **Location Search** - Find events near you with distance filters
- **Keyword Search** - Search by event name or description

### For Administrators

- **Multi-Source Ingestion** - Ticketmaster API, JHU Events, Baltimore City
- **LLM Classification** - Auto-categorize events using Ollama/OpenAI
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


## 💡 How It Works

1. **Profile Creation** → Auto-created on first visit, stored in localStorage
2. **Interest Selection** → Choose categories with weights (0.0-1.0)
3. **Get Recommendations** → Classic (dot product) or Bandit (LinUCB) algorithm
4. **Filter & Search** → By category, noise level, location, date, keywords
5. **Rate Events** → Thumbs up/down or 1-5 stars
6. **Learning Updates** → Algorithm updates interests & bandit state
7. **Better Recommendations** → Future events ranked based on feedback


