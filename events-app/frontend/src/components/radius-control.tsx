"use client";

import { Slider } from "@/components/ui/slider";
import { Label } from "@/components/ui/label";

interface RadiusControlProps {
  value: number; // in meters
  onChange: (value: number) => void;
  min?: number;
  max?: number;
}

export function RadiusControl({ 
  value, 
  onChange,
  min = 500,   // 0.5 km
  max = 25000  // 25 km
}: RadiusControlProps) {
  // Convert meters to km for display
  const valueKm = value / 1000;
  
  return (
    <div className="space-y-2">
      <div className="flex justify-between items-center">
        <Label htmlFor="radius-slider">Search Radius</Label>
        <span className="text-sm font-medium">{valueKm.toFixed(1)} km</span>
      </div>
      <Slider
        id="radius-slider"
        min={min}
        max={max}
        step={500}
        value={[value]}
        onValueChange={(values) => onChange(values[0])}
        className="w-full"
      />
      <div className="flex justify-between text-xs text-gray-500">
        <span>{(min / 1000).toFixed(1)} km</span>
        <span>{(max / 1000).toFixed(1)} km</span>
      </div>
    </div>
  );
}

