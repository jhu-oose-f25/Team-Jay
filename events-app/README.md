# Baltimore Events App

A full-stack events discovery platform for Baltimore, featuring a Next.js frontend and Python backend.

## Project Structure

```
events-app/
├── frontend/          # Next.js React application
│   ├── src/
│   │   ├── app/       # Next.js app router
│   │   ├── components/ # React components
│   │   ├── contexts/  # React contexts
│   │   ├── lib/       # Utility functions
│   │   ├── mocks/     # Mock data
│   │   └── types/     # TypeScript types
│   ├── public/        # Static assets
│   └── package.json   # Frontend dependencies
├── backend/           # Python backend
│   ├── api.py        # FastAPI application
│   ├── db.py         # Database utilities
│   ├── ingest_ticketmaster.py # Data ingestion
│   └── migrations/    # Database migrations
└── requirements.txt   # Python dependencies
```

## Features

### Frontend (Next.js)
- **Event Discovery**: Browse events with rich filtering
- **Smart Search**: Real-time search across events, venues, and categories
- **Advanced Filtering**: Filter by date, category, distance, and more
- **Responsive Design**: Mobile-first design with desktop optimization
- **Themed UI**: Warm, playful design with category-specific colors

### Backend (Python)
- **Event Management**: CRUD operations for events
- **Data Ingestion**: Import events from external sources
- **Database**: SQLite with migration support
- **API**: RESTful API for frontend consumption

## Getting Started

### Frontend Development

```bash
cd frontend
npm install
npm run dev
```

The frontend will be available at `http://localhost:3000`

### Backend Development

```bash
# Install Python dependencies
pip install -r requirements.txt

# Run the backend server
cd backend
python api.py
```

The backend API will be available at `http://localhost:8000`

## User Stories Implemented

✅ **Event Discovery**: Users can browse events they'll enjoy
✅ **Advanced Filtering**: Filter by date, category, distance, and search
✅ **Smart Ranking**: Events ranked by relevance, recency, and engagement
✅ **Rich Information**: Venue details, organizer info, pricing, attendance

## Technology Stack

### Frontend
- **Next.js 15** - React framework
- **TypeScript** - Type safety
- **Tailwind CSS** - Styling
- **Radix UI** - Component library
- **Lucide React** - Icons

### Backend
- **Python 3.x** - Backend language
- **FastAPI** - Web framework
- **SQLite** - Database
- **Pandas** - Data processing

## Development

### Frontend Commands
```bash
npm run dev      # Start development server
npm run build    # Build for production
npm run start    # Start production server
npm run lint     # Run ESLint
```

### Backend Commands
```bash
python api.py                    # Start API server
python ingest_ticketmaster.py    # Ingest event data
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

MIT License - see LICENSE file for details
