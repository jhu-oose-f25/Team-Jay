# Baltimore Events App

### Prerequisites

- Python 3.8+
- Node.js 18+
- PostgreSQL (or use hosted Supabase)

### Environment Setup

Before running the application, you must configure your environment variables:

1. **Copy the environment template:**
   ```bash
   cp env.example .env
   ```

2. **Set your DATABASE_URL in `.env`:**
   ```bash
   # For local development
   DATABASE_URL=postgresql://localhost:5432/baltimore_events
   
   # Or for Supabase (use your actual credentials)
   DATABASE_URL=postgresql://user:password@host.supabase.com:6543/postgres?sslmode=require
   ```

3. **Configure LLM (Optional - for AI event classification):**
   ```bash
   EVENT_LLM_ENABLED=true
   LLM_PROVIDER=ollama
   OLLAMA_HOST=http://localhost:11434
   ```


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

### Running Tests

**Backend Tests:**
```bash
cd backend
pytest tests/
# Or run specific test file
pytest tests/test_profiles_api.py -v
```

**Frontend Tests:**

First-time setup (install test dependencies):
```bash
cd frontend
npm install --save-dev jest @testing-library/react @testing-library/jest-dom @testing-library/user-event @swc/jest identity-obj-proxy
```

Add test scripts to `package.json`:
```json
{
  "scripts": {
    "test": "jest",
    "test:watch": "jest --watch",
    "test:coverage": "jest --coverage"
  }
}
```

Run tests:
```bash
cd frontend
npm test              # Run all tests
npm run test:watch    # Run in watch mode
npm run test:coverage # Run with coverage report
```

**Test Files:**
- `src/components/__tests__/EventCard.test.tsx` - Event card component tests
- `src/components/__tests__/FilterBar.test.tsx` - Filter functionality tests
- `src/components/__tests__/InterestsPicker.test.tsx` - Interest selection tests

Deployment link: https://baltimore-buzz-2f65aaed6fa2.herokuapp.com/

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

- **Multi-Source Events:** Ticketmaster and JHU Events (different sources)
- **Smart Categories:** JHU music events show as "Music", film screenings as "Film" (AI-classified)
- **Keyword Search:** Search bar finds events by description
- **Location Search:** Find events within a radius
- **Multi-Category Filter:** Select multiple categories at once (e.g., Music + Arts)
- **Noise Level Filter:** Filter by quiet/medium/loud events
- **Group Level Filter:** Filter by small group/large

---

### **Iteration 4 — Authentication & Social Features**

Deployment link: https://baltimore-buzz-2f65aaed6fa2.herokuapp.com/

**User Stories:**

- ✅ Create account and log in to save preferences
- ✅ Save events to personal collections
- ✅ Connect with friends and see their saved events

**Testable Features:**

**1. Authentication:**

- Sign up with email/password from the login page
- Log in with existing credentials
- User session persists across browser sessions
- Profile data (interests, bookmarks) tied to authenticated account

**2. Event Collections:**

- Click bookmark icon on any event card to save to collection
- Click user icon (top right) → "My Collections" to view saved events
- Bookmarked events persist after logout/login
- Remove events from collection by clicking bookmark icon again

**3. Social Features (Friend Requests):**

- **Setup:** Create two accounts
- **Send Friend Request:**
  - Log in as User 1
  - Search for User 2's profile and send request
- **Accept Friend Request:**
  - Log out and log in as User 2
  - Navigate to profile page and accept pending request
- **View Friend's Collections:**
  - As User 1, navigate to User 2's profile and view their collection

---

### **Iteration 5 — Reminders & Code Quality**

**User Stories:**

- Fix existing bugs such as unable to save interests
- Fix UI bugs
- Set reminders for upcoming events
- Receive notifications before events start
- Improved code quality through comprehensive code review

**Testable Features:**

**1. Event Reminders:**

- Set a reminder on any event from the event card
- Choose reminder time (1 hour, 1 day, or custom before event)
- View and manage all reminders from profile
- Receive browser notifications when reminder time arrives

**2. Save Interests:**

- After logging in, set interests, and the interest will remain saved
- Fixed bug that interest modal pops up every time

## 🔌 API Endpoints

### Profiles & Interests

- `POST /profiles` - Create user profile
- `GET /interests` - Get available interests
- `PUT /profiles/{id}/interests` - Update preferences
- `GET /profiles/{id}/interests` - Get preferences

### Events

- `GET /events` - Get personalized events
  - Query params: `profile_id`, `strategy`, `categories`, `noise_levels`, `rank_by`, `date_start`, `date_end`, `friends_only`
  - When `profile_id` is provided the response now includes `friends_attending`, `friends_interested`, `friends_attended`, `friends_bookmarked`, and `friend_activity` entries so the UI can highlight what your friends are planning to attend.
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
5. **Rate Events** → 1-5 stars
6. **Learning Updates** → Algorithm updates interests & bandit state
7. **Better Recommendations** → Future events ranked based on feedback
