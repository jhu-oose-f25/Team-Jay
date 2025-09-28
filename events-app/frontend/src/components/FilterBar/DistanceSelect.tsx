"use client";
import { Button } from "@/components/ui/button";
import { useFilterStore } from "@/lib/store";
import { Navigation } from "lucide-react";
import { useState } from "react";

const distances = [5, 10, 25, 50] as const;

export default function DistanceSelect() {
  const { distance, setDistance, coords, setCoords } = useFilterStore();
  const [isLoading, setIsLoading] = useState(false);

  const handleLocationRequest = async () => {
    if (!navigator.geolocation) {
      alert("Geolocation is not supported by this browser.");
      return;
    }

    setIsLoading(true);

    navigator.geolocation.getCurrentPosition(
      (position) => {
        const newCoords = {
          lat: position.coords.latitude,
          lng: position.coords.longitude,
        };
        setCoords(newCoords);
        if (!distance) setDistance(10); // Default to 10 miles if no distance set
        setIsLoading(false);
      },
      (error) => {
        console.error("Error getting location:", error);
        alert("Unable to get your location. Please try again or select a distance manually.");
        setIsLoading(false);
      }
    );
  };

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap gap-2">
        {distances.map((dist) => (
          <Button
            key={dist}
            variant={distance === dist ? "default" : "outline"}
            size="sm"
            onClick={() => setDistance(dist)}
            className={`rounded-lg ${
              distance === dist ? "bg-neutral-900 text-white" : "text-neutral-600"
            }`}
          >
            {dist} mi
          </Button>
        ))}
      </div>

      <Button
        variant="outline"
        size="sm"
        onClick={handleLocationRequest}
        disabled={isLoading}
        className="w-full rounded-lg"
      >
        <Navigation className="h-4 w-4 mr-2" />
        {isLoading ? "Getting location..." : "Use my location"}
      </Button>

      {coords && (
        <div className="rounded-lg bg-neutral-100 p-2">
          <p className="text-xs text-neutral-600">
            Location: {coords.lat.toFixed(4)}, {coords.lng.toFixed(4)}
          </p>
        </div>
      )}
    </div>
  );
}
