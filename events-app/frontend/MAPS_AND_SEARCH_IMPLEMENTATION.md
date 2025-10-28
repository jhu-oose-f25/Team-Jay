# Maps & Search Implementation Guide

## Overview
This guide covers the implementation of the map-based event discovery feature with combined search filters.

## New Components

### 1. SearchBar (`src/components/search-bar.tsx`)
Text search input with optional "Use my location" button.

**Props:**
- `value`: Current search query
- `onChange`: Callback for text changes
- `onUseLocation` (optional): Callback for geolocation request
- `placeholder` (optional): Input placeholder text

**Usage:**
```tsx
<SearchBar
  value={searchQuery}
  onChange={setSearchQuery}
  onUseLocation={handleUseLocation}
/>
```

### 2. RadiusControl (`src/components/radius-control.tsx`)
Slider for selecting search radius (0.5 - 25km).

**Props:**
- `value`: Radius in meters
- `onChange`: Callback when radius changes
- `min` (optional): Minimum radius in meters (default: 500)
- `max` (optional): Maximum radius in meters (default: 25000)

**Usage:**
```tsx
<RadiusControl
  value={radius}
  onChange={setRadius}
/>
```

### 3. EventsMap (`src/components/events-map.tsx`)
Interactive map with event markers using Leaflet.

**Props:**
- `items`: Array of events with lat/lon
- `center`: Map center [lat, lon]
- `zoom` (optional): Initial zoom level (default: 13)
- `onMoveEnd` (optional): Callback when map moves
- `selectedEventId` (optional): ID of selected event
- `onEventSelect` (optional): Callback when marker is clicked
- `height` (optional): Map height (default: 400)

**Features:**
- Shows "Search this area" button when map is moved
- Auto-centers on selected event
- Clickable markers with popups
- Client-side only (Leaflet requires window object)

**Usage:**
```tsx
<EventsMap
  items={events}
  center={[39.33, -76.62]}
  onMoveEnd={(center, zoom) => handleMapMove(center, zoom)}
  selectedEventId={selectedEvent?.id}
  onEventSelect={setSelectedEventId}
/>
```

### 4. EventCardWithMap (`src/components/event-card-with-map.tsx`)
Enhanced event card showing formatted address and distance.

**Props:**
- Standard event fields (title, description, etc.)
- `formatted_address`: Full address string from backend
- `distance_m` (optional): Distance in meters
- `onClick` (optional): Click handler
- `isSelected` (optional): Highlight if selected

**Usage:**
```tsx
<EventCardWithMap
  {...event}
  onClick={() => handleEventClick(event.id)}
  isSelected={selectedEventId === event.id}
/>
```

### 5. API Client (`src/lib/api-client.ts`)
Functions for calling the combined search endpoint.

**Functions:**

#### `searchEvents(params: SearchParams)`
```typescript
const results = await searchEvents({
  q: "music",
  lat: 39.33,
  lon: -76.62,
  radius: 5000,
  start: "2025-11-01T00:00:00Z",
  end: "2025-11-30T23:59:59Z",
  sort: "distance",
  limit: 20,
  offset: 0
});
```

#### `getUserLocation()`
```typescript
try {
  const { lat, lon } = await getUserLocation();
  // Use coordinates
} catch (error) {
  // Handle geolocation error
}
```

## Installation

### Required Dependencies
```bash
cd frontend
npm install react-leaflet leaflet @types/leaflet use-debounce
```

### Optional: If Label component is missing
```bash
npx shadcn-ui@latest add label
```

## Example Usage: Full Search Page

```tsx
"use client";

import { useState, useEffect } from "react";
import { useDebounce } from "use-debounce";
import { SearchBar } from "@/components/search-bar";
import { RadiusControl } from "@/components/radius-control";
import { EventsMap } from "@/components/events-map";
import { EventCardWithMap } from "@/components/event-card-with-map";
import { searchEvents, getUserLocation } from "@/lib/api-client";

export default function SearchPage() {
  // Search state
  const [query, setQuery] = useState("");
  const [debouncedQuery] = useDebounce(query, 350);
  
  // Location state
  const [center, setCenter] = useState<[number, number]>([39.33, -76.62]); // Baltimore
  const [radius, setRadius] = useState(5000); // 5km
  const [useLocation, setUseLocation] = useState(false);
  
  // Results state
  const [events, setEvents] = useState([]);
  const [selectedEventId, setSelectedEventId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  // Search when query or location changes
  useEffect(() => {
    async function search() {
      setLoading(true);
      try {
        const results = await searchEvents({
          q: debouncedQuery || undefined,
          lat: useLocation ? center[0] : undefined,
          lon: useLocation ? center[1] : undefined,
          radius: useLocation ? radius : undefined,
          limit: 50
        });
        setEvents(results.items);
      } catch (error) {
        console.error("Search failed:", error);
      } finally {
        setLoading(false);
      }
    }
    
    search();
  }, [debouncedQuery, center, radius, useLocation]);

  // Handle "Use my location"
  const handleUseLocation = async () => {
    try {
      const { lat, lon } = await getUserLocation();
      setCenter([lat, lon]);
      setUseLocation(true);
    } catch (error) {
      console.error("Failed to get location:", error);
      alert("Could not access your location. Please enable location services.");
    }
  };

  // Handle map movement
  const handleMapMove = (newCenter: [number, number], zoom: number) => {
    setCenter(newCenter);
    setUseLocation(true); // Enable location filter when map moves
  };

  return (
    <div className="container mx-auto py-6 space-y-6">
      {/* Search Controls */}
      <div className="space-y-4">
        <SearchBar
          value={query}
          onChange={setQuery}
          onUseLocation={handleUseLocation}
        />
        
        {useLocation && (
          <RadiusControl
            value={radius}
            onChange={setRadius}
          />
        )}
      </div>

      {/* Map */}
      <EventsMap
        items={events}
        center={center}
        onMoveEnd={handleMapMove}
        selectedEventId={selectedEventId || undefined}
        onEventSelect={setSelectedEventId}
        height={500}
      />

      {/* Results */}
      <div>
        <h2 className="text-2xl font-bold mb-4">
          {events.length} Events Found
        </h2>
        
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {events.map(event => (
            <EventCardWithMap
              key={event.id}
              {...event}
              onClick={() => setSelectedEventId(event.id)}
              isSelected={selectedEventId === event.id}
            />
          ))}
        </div>
      </div>
    </div>
  );
}
```

## Mobile Responsive

All components are mobile-responsive:
- SearchBar hides "Use my location" text on small screens
- Map is fully touch-enabled
- Cards stack vertically on mobile
- Radius control works with touch gestures

## Performance Considerations

1. **Debouncing**: Text search is debounced (350ms) to reduce API calls
2. **Map Movement**: "Search this area" only triggers on user action
3. **Client-side Rendering**: Map component loads only in browser (Leaflet requirement)
4. **Lazy Loading**: Consider virtualizing long event lists

## Styling

All components use Tailwind CSS and shadcn/ui components for consistent styling.

## Accessibility

- Keyboard navigation supported
- ARIA labels on interactive elements
- Screen reader friendly
- Focus indicators

## Known Limitations

1. **Leaflet SSR**: Map component won't render during server-side rendering (by design)
2. **Browser Geolocation**: Requires HTTPS in production
3. **Map Tiles**: Uses free OpenStreetMap tiles (rate limited for high traffic)

## Production Checklist

- [ ] Set `NEXT_PUBLIC_API_URL` environment variable
- [ ] Use HTTPS for geolocation to work
- [ ] Consider paid map tile provider for production
- [ ] Add error boundaries around map component
- [ ] Implement proper loading states
- [ ] Add analytics tracking for search queries
- [ ] Test on mobile devices

## API Endpoint Reference

### Combined Search
`GET /events/search`

**Query Parameters:**
- `q` (optional): Text query
- `lat`, `lon`, `radius` (optional): Location filter
- `start`, `end` (optional): Date range
- `sort` (optional): `relevance`, `distance`, or `time`
- `limit`, `offset`: Pagination

**Response:**
```json
{
  "items": [{
    "id": "...",
    "title": "...",
    "formatted_address": "123 Main St, Baltimore, MD 21201",
    "distance_m": 1234.5,
    "lat": 39.33,
    "lon": -76.62,
    ...
  }],
  "count": 20,
  "filters": {...},
  "sort": "distance",
  "latency_ms": 45.2
}
```

## Troubleshooting

### Map not loading
- Check browser console for errors
- Ensure Leaflet CSS is loaded
- Verify component is client-side only

### Geolocation not working
- Confirm HTTPS (required for production)
- Check browser permissions
- Test with different browsers

### Address not showing
- Backend must include `street`, `city`, `state`, `postal_code` fields
- `formatted_address` is auto-generated by backend
- Falls back to venue_name + city if address missing

