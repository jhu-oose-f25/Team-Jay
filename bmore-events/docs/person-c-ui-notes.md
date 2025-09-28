# Person C UI Notes - Baltimore Buzz Events App

## Design System Overview

### Color Tokens (CSS Variables)
The app uses a warm, playful color palette defined in `src/app/globals.css`:

```css
:root {
  --bg: #fffaf6;        /* soft warm cream background */
  --fg: #1e1b16;        /* dark text */
  --brand: #ff7a59;     /* peach/coral primary */
  --brand-600: #ff6a45; /* darker brand variant */
  --brand-700: #e4552f; /* darkest brand variant */
  --accent: #ffd166;    /* sunny accent */
  --mint: #7ad9c0;      /* mint green */
  --lavender: #b7a4ff;  /* lavender purple */
  --card: #ffffff;      /* card background */
  --muted: #6b645b;     /* muted text */
}
```

### Typography
- **Display Font**: Inter (fallback: Sora, system-ui) - weight 700
- **Body Font**: Inter (fallback: system-ui) - weight 400/500
- **Scale**: 
  - Section headers: `text-2xl` (24px)
  - Card titles: `text-xl` (20px) 
  - Body text: `text-base` (16px)
  - Meta text: `text-sm` (14px)

### Spacing & Layout
- **Radius**: `--radius: 16px` (rounded-2xl vibe)
- **Utilities**: `.rounded-card`, `.rounded-pill`
- **Shadows**: Two-layer system
  - Soft: `shadow-soft` (low elevation)
  - Elevated: `shadow-elevated` (higher elevation)
- **Grid gaps**: `gap-6` (24px) for consistent spacing
- **Card padding**: `p-5` (20px) for comfortable content spacing

### Motion & Interactions
- **Transitions**: 200ms ease-in-out for all interactions
- **Hover effects**: Cards lift with `translate-y-[-2px]`
- **Focus rings**: Brand color with `focus-ring` utility
- **Skeleton shimmer**: Animated loading state
- **Reduced motion**: Respects `prefers-reduced-motion`

## Component APIs

### EventCard
```tsx
interface EventCardProps {
  event: EventItem;
}

// Features:
// - 16:9 aspect ratio image area
// - Date badge overlay (top-left)
// - Category emoji placeholder for missing images
// - Category chips with color coding
// - Bookmark button (local state only)
// - Why this? tooltip with reasonBlurb
// - Accessibility: semantic article, aria-labels
```

### EventGrid
```tsx
interface EventGridProps {
  items: EventItem[];
  isLoading?: boolean;
  onLoadMore?: () => void;
  hasMore?: boolean;
}

// Features:
// - Responsive grid (1/2/3 columns)
// - Skeleton loading state
// - Load more button
// - Empty state with emoji
// - Aria-live announcements
```

### FilterBar
```tsx
interface FilterBarProps {
  value: {
    datePreset?: 'Today' | 'This Weekend' | 'Next 7 Days' | 'All';
    categories?: Category[];
    distance?: 5 | 10 | 25 | 50;
  };
  onChange?: (next: FilterBarProps['value']) => void;
  onClear?: () => void;
}

// Features:
// - Presentational only (no state management)
// - Desktop: horizontal layout with active filter badges
// - Mobile: sheet overlay with vertical layout
// - Category multi-select with checkboxes
// - Clear filters functionality
```

### WhyThisExplainer
```tsx
interface WhyThisProps {
  reason: string;
  className?: string;
}

// Features:
// - Info icon with tooltip
// - Accessible button with aria-label
// - Hover and focus states
```

## Data Layer Integration

### How to Swap Data Layer
Currently using mock data in `src/lib/data.ts`:

```tsx
// Replace this function with real API call
export async function fetchEventsMock(page = 1, pageSize = 12): Promise<{items: EventItem[], total: number}>

// Example real implementation:
export async function fetchEvents(page = 1, pageSize = 12, filters?: FilterParams) {
  const response = await fetch(`/api/events?page=${page}&limit=${pageSize}`, {
    method: 'POST',
    body: JSON.stringify(filters)
  });
  return response.json();
}
```

### EventItem Type
```tsx
export interface EventItem {
  id: string;
  title: string;
  startAt: string; // ISO date
  endAt?: string;  // ISO date
  venueName: string;
  addressShort?: string; // e.g., "Fells Point"
  city?: string;
  distanceMiles?: number;
  categories: Category[];
  thumbnailUrl?: string;
  popularity?: number; // 0-100 score
  reasonBlurb?: string; // e.g., "New this week · trending"
}
```

## How Person D Consumes FilterBar

The FilterBar is designed to be controlled by a parent component:

```tsx
// In your global state management (Zustand/Redux/etc.)
const [filters, setFilters] = useState({
  datePreset: 'All',
  categories: [],
  distance: 25
});

// Pass to FilterBar
<FilterBar
  value={filters}
  onChange={setFilters}
  onClear={() => setFilters({ datePreset: 'All', categories: [], distance: 25 })}
/>

// Use filters in API calls
const events = await fetchEvents(page, pageSize, filters);
```

## What Person C Intentionally Did NOT Implement

### Filtering Logic
- No actual filtering of events based on selected filters
- FilterBar is purely presentational
- No URL parameter synchronization
- No global state management

### API Integration
- No real API endpoints
- No error handling for network failures
- No caching or data persistence
- No search functionality (search input is visual only)

### Advanced Features
- No event detail pages
- No user authentication
- No bookmark persistence
- No event creation/editing
- No real-time updates
- No geolocation-based distance calculation

### Performance Optimizations
- No virtual scrolling for large lists
- No image lazy loading
- No code splitting beyond Next.js defaults
- No service worker for offline support

## Accessibility Features Implemented

- **Semantic HTML**: Proper article, heading, and button elements
- **ARIA labels**: All interactive elements have descriptive labels
- **Focus management**: Visible focus rings with brand color
- **Screen reader support**: Aria-live regions for dynamic content
- **Keyboard navigation**: Full keyboard accessibility
- **Color contrast**: Meets WCAG AA standards (4.5:1 ratio)
- **Reduced motion**: Respects user preferences

## File Structure
```
src/
├── app/
│   ├── globals.css          # Theme and utilities
│   ├── layout.tsx           # App shell with header/footer
│   └── page.tsx             # Home feed page
├── components/
│   ├── ui/                  # shadcn/ui components
│   ├── event-card.tsx       # Event card component
│   ├── event-grid.tsx       # Grid layout component
│   ├── filter-bar.tsx       # Filter controls
│   ├── site-header.tsx      # App header
│   ├── site-footer.tsx      # App footer
│   ├── empty-state.tsx      # Empty state component
│   ├── error-state.tsx      # Error state component
│   └── why-this.tsx         # Tooltip component
├── lib/
│   └── data.ts              # Mock data helper
├── types/
│   └── event.ts             # TypeScript definitions
└── mocks/
    └── events.json          # Mock event data
```

## Next Steps for Person D

1. **Implement filtering logic** in the home page or a custom hook
2. **Add global state management** (Zustand recommended)
3. **Connect to real API** by replacing `fetchEventsMock`
4. **Add URL parameter sync** for shareable filtered views
5. **Implement search functionality** with debounced input
6. **Add event detail pages** with routing
7. **Implement user authentication** and bookmark persistence
8. **Add real-time updates** with WebSocket or polling
9. **Optimize performance** with virtual scrolling and lazy loading
10. **Add testing** with Jest and React Testing Library
