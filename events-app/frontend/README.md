# CharmCity Events Frontend

A Next.js 15 + TypeScript frontend for discovering events in Baltimore. Built with Tailwind CSS, shadcn/ui, and a warm, playful aesthetic.

## Features

- **Event Feed**: Browse events with filtering and pagination
- **Smart Filters**: Filter by date, categories, and distance
- **Location Support**: Use your location to find nearby events
- **Responsive Design**: Works on mobile and desktop
- **Mock Mode**: Works without backend using local mock data
- **Accessibility**: Full keyboard navigation and screen reader support

## Tech Stack

- **Framework**: Next.js 15 with App Router
- **Language**: TypeScript
- **Styling**: Tailwind CSS with custom warm brand palette
- **UI Components**: shadcn/ui
- **State Management**: Zustand
- **Data Fetching**: SWR
- **Animations**: Framer Motion
- **Icons**: Lucide React

## Getting Started

1. **Install dependencies**:
   ```bash
   npm install
   ```

2. **Set up environment variables**:
   Create a `.env.local` file:
   ```env
   NEXT_PUBLIC_BACKEND_URL=http://localhost:8000
   NEXT_PUBLIC_USE_MOCKS=true
   ```

3. **Run the development server**:
```bash
npm run dev
   ```

4. **Open your browser**:
   Navigate to [http://localhost:3000](http://localhost:3000)

## Configuration

### Mock Mode
When `NEXT_PUBLIC_USE_MOCKS=true`, the app uses local mock data instead of calling the backend API. This is perfect for development and testing.

### Backend Integration
When `NEXT_PUBLIC_USE_MOCKS=false`, the app will call the backend API at `NEXT_PUBLIC_BACKEND_URL`.

## Project Structure

```
src/
├── app/                    # Next.js App Router
│   ├── layout.tsx         # Root layout
│   └── page.tsx           # Home page
├── components/            # React components
│   ├── ui/               # shadcn/ui components
│   ├── SiteHeader.tsx    # Site header
│   ├── FilterBar/        # Filter components
│   └── Event/            # Event-related components
└── lib/                  # Utilities and configuration
    ├── api.ts            # API client
    ├── types.ts          # TypeScript types
    ├── store.ts          # Zustand store
    ├── mock.ts           # Mock data and functions
    └── format.ts         # Date/time formatting
```

## Features Implemented

### ✅ Core Features
- Event feed with pagination
- Date preset filters (Today, Weekend, Next 7, All)
- Category filtering (Music, Arts, Volunteering, Tech, Social, Outdoors)
- Distance filtering with location support
- Active filter chips with removal
- Responsive grid layout
- Loading states and error handling
- Empty state when no events match

### ✅ UI/UX Features
- Warm, playful design with custom brand colors
- Smooth animations and hover effects
- Mobile-first responsive design
- Accessibility features (ARIA labels, keyboard navigation)
- Tooltips for additional information
- "Soon" badges for upcoming events

### ✅ Technical Features
- TypeScript for type safety
- URL state synchronization
- Persistent filter preferences
- Mock data fallback
- Error boundaries and graceful degradation
- Performance optimizations (SWR caching)

## Development

### Adding New Event Categories
1. Update the `CategorySlug` type in `src/lib/types.ts`
2. Add the category to the categories array in `CategorySelect.tsx`
3. Add color mapping in `EventCard.tsx`

### Customizing the Design
- Brand colors are defined in `tailwind.config.ts`
- Global styles are in `src/app/globals.css`
- Component styles use Tailwind classes

### Adding New Filters
1. Update the `FilterParams` interface in `types.ts`
2. Add state and actions to the Zustand store
3. Create filter component
4. Add to FilterBar component
5. Update URL synchronization logic

## Deployment

The app can be deployed to any platform that supports Next.js:

- **Vercel** (recommended)
- **Netlify**
- **AWS Amplify**
- **Railway**

Make sure to set the environment variables in your deployment platform.

## Browser Support

- Chrome (latest)
- Firefox (latest)
- Safari (latest)
- Edge (latest)

## License

MIT