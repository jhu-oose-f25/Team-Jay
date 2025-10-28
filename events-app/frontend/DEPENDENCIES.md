# Frontend Dependencies for Map Features

## Required Packages

To use the map and search components, install the following dependencies:

```bash
cd frontend
npm install react-leaflet leaflet @types/leaflet use-debounce
```

### Package Details

1. **react-leaflet** (~4.2.1)
   - React wrapper for Leaflet maps
   - Provides React components for map interactions
   - Used in: `src/components/events-map.tsx`

2. **leaflet** (~1.9.4)
   - Core mapping library
   - Handles map rendering, tiles, markers
   - Client-side only (requires window object)

3. **@types/leaflet** (~1.9.8)
   - TypeScript type definitions for Leaflet
   - Development dependency

4. **use-debounce** (~10.0.0)
   - React hook for debouncing values
   - Used to debounce search input (350ms)
   - Reduces API calls during typing

## Optional: If Missing shadcn/ui Components

If you get errors about missing UI components, install them:

```bash
# If Label component is missing
npx shadcn-ui@latest add label

# If Slider component is missing
npx shadcn-ui@latest add slider
```

## Verify Installation

After installation, verify the packages:

```bash
npm list react-leaflet leaflet use-debounce
```

Expected output:
```
├── leaflet@1.9.4
├── react-leaflet@4.2.1
├── @types/leaflet@1.9.8
└── use-debounce@10.0.0
```

## Usage in Next.js

Leaflet requires client-side rendering. Our `EventsMap` component handles this automatically with:

```tsx
"use client";  // Mark as client component
```

The component dynamically imports Leaflet only on the client side to avoid SSR issues.

## CDN Alternative (Not Recommended)

If you prefer not to install packages, you can use CDN links, but this is not recommended for production:

```html
<!-- In your layout.tsx -->
<link
  rel="stylesheet"
  href="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css"
/>
<script src="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js"></script>
```

## Troubleshooting

### Issue: "Cannot find module 'leaflet'"
**Solution**: Run `npm install leaflet react-leaflet @types/leaflet`

### Issue: Map markers not showing
**Solution**: Ensure Leaflet CSS is loaded. The EventsMap component includes it automatically.

### Issue: "window is not defined" error
**Solution**: Ensure the component is marked with `"use client"` and only renders on the client side. Our EventsMap component handles this.

### Issue: Map not responsive
**Solution**: Set a specific height on the map container. Default is 400px, but you can customize with the `height` prop.

## Environment Variables

Create a `.env.local` file in the frontend directory:

```bash
# API endpoint
NEXT_PUBLIC_API_URL=http://localhost:8000

# For production
# NEXT_PUBLIC_API_URL=https://api.yourdomain.com
```

## Development

```bash
npm run dev
```

Visit http://localhost:3000 to see your changes.

## Production Build

```bash
npm run build
npm start
```

Ensure HTTPS is enabled in production for geolocation features to work.

