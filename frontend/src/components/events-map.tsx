"use client";

import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { MapPin } from "lucide-react";

// Note: This is a client-side only component due to Leaflet's window dependency
// Install: npm install react-leaflet leaflet @types/leaflet

interface EventMarker {
  id: string;
  lat: number;
  lon: number;
  title: string;
  venue_name?: string;
  start_time?: string;
}

interface EventsMapProps {
  items: EventMarker[];
  center: [number, number];
  zoom?: number;
  onMoveEnd?: (center: [number, number], zoom: number) => void;
  selectedEventId?: string;
  onEventSelect?: (id: string) => void;
  height?: number | string;
}

export function EventsMap({ 
  items, 
  center, 
  zoom = 13,
  onMoveEnd,
  selectedEventId,
  onEventSelect,
  height = 400
}: EventsMapProps) {
  const mapRef = useRef<any>(null);
  const [isClient, setIsClient] = useState(false);
  const [hasMapMoved, setHasMapMoved] = useState(false);
  const [L, setL] = useState<any>(null);
  const [ReactLeaflet, setReactLeaflet] = useState<any>(null);

  // Only load Leaflet on client side
  useEffect(() => {
    setIsClient(true);
    
    // Dynamic import of Leaflet (client-side only)
    Promise.all([
      import('leaflet'),
      import('react-leaflet')
    ]).then(([leaflet, reactLeaflet]) => {
      setL(leaflet.default);
      setReactLeaflet(reactLeaflet);
      
      // Fix Leaflet default marker icon issue
      delete (leaflet.default.Icon.Default.prototype as any)._getIconUrl;
      leaflet.default.Icon.Default.mergeOptions({
        iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon-2x.png',
        iconUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon.png',
        shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-shadow.png',
      });
    });
  }, []);

  // Server-side rendering fallback
  if (!isClient || !L || !ReactLeaflet) {
    return (
      <div 
        className="bg-gray-100 rounded-lg flex items-center justify-center"
        style={{ height }}
      >
        <div className="text-gray-500">Loading map...</div>
      </div>
    );
  }

  const { MapContainer, TileLayer, Marker, Popup, useMapEvents } = ReactLeaflet;

  // Hook to detect map movement
  const MapEventHandler = () => {
    const map = useMapEvents({
      moveend: () => {
        const c = map.getCenter();
        const z = map.getZoom();
        setHasMapMoved(true);
        if (onMoveEnd) {
          onMoveEnd([c.lat, c.lng], z);
        }
      },
    });

    // Center on selected event
    useEffect(() => {
      if (selectedEventId && mapRef.current) {
        const selectedItem = items.find(i => i.id === selectedEventId);
        if (selectedItem && selectedItem.lat && selectedItem.lon) {
          map.setView([selectedItem.lat, selectedItem.lon], 15, { animate: true });
        }
      }
    }, [selectedEventId, map]);

    return null;
  };

  const handleSearchThisArea = () => {
    if (mapRef.current && onMoveEnd) {
      const map = mapRef.current;
      const c = map.getCenter();
      const z = map.getZoom();
      onMoveEnd([c.lat, c.lng], z);
      setHasMapMoved(false);
    }
  };

  return (
    <div className="relative">
      <link
        rel="stylesheet"
        href="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css"
      />
      
      <MapContainer
        center={center}
        zoom={zoom}
        style={{ height, borderRadius: '0.5rem' }}
        ref={mapRef}
      >
        <MapEventHandler />
        
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        
        {items
          .filter(item => item.lat && item.lon)
          .map(item => (
            <Marker
              key={item.id}
              position={[item.lat!, item.lon!]}
              eventHandlers={{
                click: () => {
                  if (onEventSelect) {
                    onEventSelect(item.id);
                  }
                }
              }}
            >
              <Popup>
                <div className="text-sm">
                  <p className="font-semibold">{item.title}</p>
                  {item.venue_name && (
                    <p className="text-gray-600 flex items-center gap-1 mt-1">
                      <MapPin className="h-3 w-3" />
                      {item.venue_name}
                    </p>
                  )}
                  {item.start_time && (
                    <p className="text-gray-500 text-xs mt-1">
                      {new Date(item.start_time).toLocaleDateString()}
                    </p>
                  )}
                </div>
              </Popup>
            </Marker>
          ))}
      </MapContainer>

      {/* "Search this area" button */}
      {hasMapMoved && onMoveEnd && (
        <div className="absolute top-4 left-1/2 transform -translate-x-1/2 z-[1000]">
          <Button
            onClick={handleSearchThisArea}
            size="sm"
            className="shadow-lg"
          >
            Search this area
          </Button>
        </div>
      )}
    </div>
  );
}

