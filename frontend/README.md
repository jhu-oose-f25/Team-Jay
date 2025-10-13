# Baltimore Events App - Frontend

A modern React/Next.js frontend for the Baltimore Events discovery platform with personalized recommendations and user feedback.

## Features

### ✅ Implemented Features

- **Profile Management**: Automatic profile creation and localStorage persistence
- **Interest-Based Personalization**: Multi-select interest picker with weight sliders
- **Personalized Feed**: AI-powered event recommendations with explanation chips
- **Feedback System**: Thumbs up/down and star ratings with real-time learning
- **Modern UI**: Clean, responsive design with loading states and error handling
- **Real-time Updates**: Feed refreshes after feedback submission

### 🎯 Key Components

- **ProfileProvider**: Manages user profile and interest preferences
- **InterestsPicker**: Interactive interest selection with weight controls
- **FeedbackWidget**: Rating system integrated into event cards
- **EventCard**: Enhanced with explanation chips and feedback widgets
- **Personalized Feed**: Bandit algorithm integration with explanation display

## Setup Instructions

### Prerequisites

- Node.js 18+ 
- npm or yarn
- Backend API running on `http://localhost:8000`

### Installation

1. **Install Dependencies**
   ```bash
   cd events-app/frontend
   npm install
   ```

2. **Environment Configuration**
   The `.env.local` file is already configured with:
   ```
   VITE_API_BASE=http://localhost:8000
   ```

3. **Start Development Server**
   ```bash
   npm run dev
   ```

4. **Verify Setup**
   - Open `http://localhost:3000`
   - Check browser console for successful API connection
   - Verify profile creation in localStorage
   - Test interest picker functionality

### API Integration

The frontend integrates with these backend endpoints:

- `POST /profiles` - Create user profile
- `GET /interests` - Fetch available interests
- `PUT /profiles/{id}/interests` - Update user preferences
- `GET /events?profile_id=...&strategy=bandit&explain=true` - Personalized events
- `POST /feedback` - Submit event ratings

### Development Workflow

1. **Profile Bootstrap**: On first visit, automatically creates profile and stores UUID in localStorage
2. **Interest Selection**: Modal appears for new users to set preferences
3. **Personalized Feed**: Events ranked using bandit algorithm with explanation chips
4. **Feedback Loop**: User ratings improve future recommendations

### Testing the End-to-End Flow

1. **Fresh User Experience**:
   - Clear localStorage
   - Visit homepage
   - Profile created automatically
   - Interest picker modal appears
   - Set preferences and continue

2. **Personalized Recommendations**:
   - Events show explanation chips
   - Feed updates based on interests
   - Status indicator shows "Personalized"

3. **Feedback System**:
   - Rate events using thumbs up/down or stars
   - Feed refreshes after rating
   - Recommendations improve over time

### Troubleshooting

**Backend Connection Issues**:
- Verify backend is running on port 8000
- Check browser network tab for API calls
- Fallback to mock data if backend unavailable

**Profile Issues**:
- Check localStorage for `profile_id`
- Clear localStorage to reset profile
- Check browser console for API errors

**Interest Picker Issues**:
- Verify `/interests` endpoint returns data
- Check network tab for PUT request to `/profiles/{id}/interests`

### Production Deployment

1. **Build for Production**:
   ```bash
   npm run build
   ```

2. **Environment Variables**:
   Update `VITE_API_BASE` to production API URL

3. **Deploy**:
   Deploy the `out` directory to your hosting platform

## Architecture

### State Management
- **ProfileContext**: Global profile and interest state
- **SearchContext**: Search and filter state
- **Local State**: Component-level UI state

### Component Structure
```
src/
├── app/
│   ├── layout.tsx          # Root layout with providers
│   └── page.tsx            # Main events page
├── components/
│   ├── interests-picker.tsx # Interest selection modal
│   ├── feedback-widget.tsx   # Rating component
│   ├── event-card.tsx       # Enhanced event display
│   └── ui/                  # Reusable UI components
├── contexts/
│   ├── profile-context.tsx  # Profile management
│   └── search-context.tsx    # Search state
└── lib/
    └── api.ts              # API integration functions
```

### Key Features Implementation

**Profile Bootstrap (E2)**:
- Automatic profile creation on first load
- localStorage persistence
- Profile ID passed to all API calls

**Interest Picker (E3)**:
- Multi-select with weight sliders (0-1)
- Real-time preference updates
- Modal interface for better UX

**Personalized Feed (E4)**:
- Bandit algorithm integration
- Explanation chips display
- Dynamic feed updates

**Feedback Widget (E5)**:
- Multiple rating options (thumbs, stars)
- Real-time feedback submission
- Feed refresh after rating

**UX Polish (E6)**:
- Loading states throughout
- Error handling and toasts
- Responsive design
- Accessibility features

## Contributing

1. Follow existing code patterns
2. Add proper TypeScript types
3. Include error handling
4. Test with both backend and mock data
5. Update this README for new features

## License

MIT License - see LICENSE file for details