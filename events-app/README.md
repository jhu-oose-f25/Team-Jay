# Baltimore Events App

A full-stack events discovery platform for Baltimore with AI-powered personalized recommendations.

**Tech Stack:** Next.js · Python FastAPI · PostgreSQL · LinUCB Bandit Algorithm

---

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- Node.js 18+
- npm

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

## ✨ Features

### For Users

- **Personalized Recommendations** - AI suggests events based on your interests
- **Interest Profiles** - Select & weight preferences (Music, Arts, Tech, Social, Volunteering, Outdoors)
- **Feedback System** - Rate events with 👍👎 or ⭐ (1-5 stars)
- **Adaptive Learning** - Recommendations improve as you rate more events
- **Smart Explanations** - See why each event was recommended

### Technical

- **LinUCB Bandit Algorithm** - Balances exploration vs exploitation
- **Real-time Learning** - Preferences update from user feedback
- **Profile Management** - Auto-creates profiles with localStorage persistence
- **Smart Ranking** - By relevance, recency, distance, and user preferences

---

## 🛠️ Development

### Run Full Stack

```bash
./start-fullstack.sh
```

### Run Backend Only

```bash
cd backend
python -m uvicorn api:app --port 8000 --reload
```

### Run Frontend Only

```bash
cd frontend
npm run dev
```

### Run Tests

```bash
cd backend
python tests/test_feedback.py
python tests/test_ranking.py
```

### Kill Processes

```bash
lsof -ti:8000 -ti:3000 | xargs kill -9
```

---

## 📁 Project Structure

```
events-app/
├── backend/
│   ├── api.py              # FastAPI endpoints
│   ├── bandit.py           # LinUCB algorithm & learning
│   ├── db.py               # Database utilities
│   ├── migrations/         # Database migrations
│   └── tests/              # Test suite
├── frontend/
│   └── src/
│       ├── components/
│       │   ├── feedback-widget.tsx    # Rating system
│       │   ├── interests-picker.tsx   # Interest selection
│       │   └── event-card.tsx         # Event display
│       ├── contexts/
│       │   └── profile-context.tsx    # User state management
│       └── lib/
│           └── api.ts                 # API integration
├── start-fullstack.sh      # 🚀 Main launch script
└── requirements.txt        # Python dependencies
```

---

## 🔌 API Endpoints

### Profiles & Interests

| Method | Endpoint                   | Description             |
| ------ | -------------------------- | ----------------------- |
| POST   | `/profiles`                | Create user profile     |
| GET    | `/interests`               | Get available interests |
| PUT    | `/profiles/{id}/interests` | Update user preferences |
| GET    | `/profiles/{id}/interests` | Get user preferences    |

### Events

| Method | Endpoint  | Description             |
| ------ | --------- | ----------------------- |
| GET    | `/events` | Get personalized events |

**Query Params:** `profile_id`, `strategy` (classic/bandit), `explain`, `rank_by`, `date_start`, `date_end`

### Feedback

| Method | Endpoint                   | Description               |
| ------ | -------------------------- | ------------------------- |
| POST   | `/feedback`                | Submit rating (1-5 stars) |
| GET    | `/feedback?profile_id=xxx` | Get feedback history      |

**Request Body:**

```json
{
  "profile_id": "uuid",
  "event_id": "uuid",
  "rating": 1-5,
  "review_text": "optional",
  "would_recommend": true
}
```

### Health

| Method | Endpoint   | Description  |
| ------ | ---------- | ------------ |
| GET    | `/healthz` | Health check |

**Full API Docs:** http://localhost:8000/docs

---

## 💡 How It Works

1. **Profile Creation** → Auto-created on first visit, stored in localStorage
2. **Interest Selection** → Choose 6 categories with weights (0.0-1.0)
3. **Get Recommendations** → Classic (dot product) or Bandit (LinUCB) algorithm
4. **Rate Events** → Thumbs up/down or 1-5 stars
5. **Learning Updates** → Algorithm updates user interests & bandit state
6. **Better Recommendations** → Future events ranked based on your feedback

---

## 🧪 Testing Feedback

1. Start app: `./start-fullstack.sh`
2. Open http://localhost:3000
3. Set interests (modal appears for new users)
4. Rate events with 👍👎 or ⭐⭐⭐⭐⭐
5. Watch feed refresh with improved recommendations!

---

## 🐛 Troubleshooting

### Port Already in Use

```bash
lsof -ti:8000 -ti:3000 | xargs kill -9
./start-fullstack.sh
```

### Module Not Found (Python)

```bash
cd events-app
export PYTHONPATH=$(pwd)
python -m uvicorn backend.api:app --port 8000
```

### Missing Dependencies

```bash
# Python
pip install -r requirements.txt

# Frontend
cd frontend && npm install && cd ..
```

### View Backend Logs

**Terminal 1:**

```bash
cd events-app
python -m uvicorn backend.api:app --port 8000
```

**Terminal 2:**

```bash
cd frontend && npm run dev
```

---

## 🏗️ Tech Stack

**Frontend:** Next.js 15 · TypeScript · Tailwind CSS · Radix UI · React Context

**Backend:** Python 3.8+ · FastAPI · SQLAlchemy · PostgreSQL (Supabase) · NumPy · Uvicorn

**ML/Algorithms:** LinUCB Contextual Bandit · Online Learning · Vector Embeddings

---

**Code Style:** Python (PEP 8) · TypeScript (existing patterns) · Clear commit messages

---

## 📚 Additional Resources

- **Backend API Examples:** `backend/README`
- **Frontend Details:** `frontend/README.md`
- **Ranking Tests:** `RANKING_TEST_GUIDE.md`

---

## 👥 Team

Built by **Team Jay** for OOSE Fall 2024

---

## 📝 License

MIT License
