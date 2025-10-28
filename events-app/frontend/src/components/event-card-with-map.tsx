"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Calendar, MapPin, Navigation } from "lucide-react";
import { formatDistance } from "@/lib/utils";

interface EventCardWithMapProps {
  id: string;
  title: string;
  description?: string;
  start_time: string;
  end_time?: string;
  venue_name?: string;
  formatted_address?: string;
  city?: string;
  state?: string;
  category?: string;
  distance_m?: number;
  lat?: number;
  lon?: number;
  onClick?: () => void;
  isSelected?: boolean;
}

export function EventCardWithMap({
  id,
  title,
  description,
  start_time,
  end_time,
  venue_name,
  formatted_address,
  city,
  state,
  category,
  distance_m,
  lat,
  lon,
  onClick,
  isSelected = false,
}: EventCardWithMapProps) {
  const startDate = new Date(start_time);
  const endDate = end_time ? new Date(end_time) : null;

  // Format the address display
  const displayAddress = formatted_address?.trim() || 
    [venue_name, city, state].filter(Boolean).join(", ") ||
    "Location TBD";

  return (
    <Card
      className={`cursor-pointer transition-all hover:shadow-lg ${
        isSelected ? "ring-2 ring-blue-500" : ""
      }`}
      onClick={onClick}
    >
      <CardHeader className="pb-3">
        <div className="flex items-start justify-between gap-2">
          <CardTitle className="text-lg line-clamp-2">{title}</CardTitle>
          {category && (
            <Badge variant="secondary" className="shrink-0">
              {category}
            </Badge>
          )}
        </div>
      </CardHeader>

      <CardContent className="space-y-3">
        {/* Date/Time */}
        <div className="flex items-start gap-2 text-sm">
          <Calendar className="h-4 w-4 mt-0.5 text-gray-500 shrink-0" />
          <div className="flex flex-col">
            <span className="font-medium">
              {startDate.toLocaleDateString("en-US", {
                weekday: "short",
                month: "short",
                day: "numeric",
                year: "numeric",
              })}
            </span>
            <span className="text-gray-600">
              {startDate.toLocaleTimeString("en-US", {
                hour: "numeric",
                minute: "2-digit",
              })}
              {endDate && (
                <> - {endDate.toLocaleTimeString("en-US", {
                  hour: "numeric",
                  minute: "2-digit",
                })}</>
              )}
            </span>
          </div>
        </div>

        {/* Location */}
        <div className="flex items-start gap-2 text-sm">
          <MapPin className="h-4 w-4 mt-0.5 text-gray-500 shrink-0" />
          <div className="flex flex-col">
            {venue_name && (
              <span className="font-medium">{venue_name}</span>
            )}
            <span className="text-gray-600 line-clamp-2">
              {displayAddress}
            </span>
          </div>
        </div>

        {/* Distance (if available) */}
        {distance_m !== undefined && distance_m !== null && (
          <div className="flex items-center gap-2 text-sm">
            <Navigation className="h-4 w-4 text-gray-500" />
            <span className="text-gray-600">
              {formatDistance(distance_m)} away
            </span>
          </div>
        )}

        {/* Description preview */}
        {description && (
          <p className="text-sm text-gray-600 line-clamp-2 mt-2">
            {description}
          </p>
        )}
      </CardContent>
    </Card>
  );
}

