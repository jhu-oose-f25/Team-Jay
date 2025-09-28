"use client";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { useFilterStore } from "@/lib/store";
import { X } from "lucide-react";

const categoryLabels: Record<string, string> = {
  music: "Music",
  arts: "Arts",
  volunteering: "Volunteering",
  tech: "Tech",
  social: "Social",
  outdoors: "Outdoors",
};

export default function ActiveChips() {
  const {
    datePreset,
    categories,
    distance,
    coords,
    setDatePreset,
    setCategories,
    setDistance,
    setCoords,
  } = useFilterStore();

  const hasActiveFilters =
    datePreset !== "all" ||
    categories.length > 0 ||
    distance !== null ||
    coords !== null;

  if (!hasActiveFilters) return null;

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap gap-2">
        {datePreset !== "all" && (
          <Badge variant="secondary" className="rounded-full bg-neutral-100 text-neutral-700">
            {datePreset.charAt(0).toUpperCase() + datePreset.slice(1)}
            <Button
              variant="ghost"
              size="sm"
              className="ml-1 h-auto p-0 hover:bg-neutral-200 rounded-full"
              onClick={() => setDatePreset("all")}
              aria-label={`Remove ${datePreset} filter`}
            >
              <X className="h-3 w-3" />
            </Button>
          </Badge>
        )}

        {categories.map((category) => (
          <Badge key={category} variant="secondary" className="rounded-full bg-neutral-100 text-neutral-700">
            {categoryLabels[category]}
            <Button
              variant="ghost"
              size="sm"
              className="ml-1 h-auto p-0 hover:bg-neutral-200 rounded-full"
              onClick={() => setCategories(categories.filter((c) => c !== category))}
              aria-label={`Remove ${category} filter`}
            >
              <X className="h-3 w-3" />
            </Button>
          </Badge>
        ))}

        {distance && (
          <Badge variant="secondary" className="rounded-full bg-neutral-100 text-neutral-700">
            {distance} mi
            <Button
              variant="ghost"
              size="sm"
              className="ml-1 h-auto p-0 hover:bg-neutral-200 rounded-full"
              onClick={() => setDistance(null)}
              aria-label={`Remove ${distance} mile filter`}
            >
              <X className="h-3 w-3" />
            </Button>
          </Badge>
        )}

        {coords && (
          <Badge variant="secondary" className="rounded-full bg-neutral-100 text-neutral-700">
            Location
            <Button
              variant="ghost"
              size="sm"
              className="ml-1 h-auto p-0 hover:bg-neutral-200 rounded-full"
              onClick={() => setCoords(null)}
              aria-label="Remove location filter"
            >
              <X className="h-3 w-3" />
            </Button>
          </Badge>
        )}
      </div>
    </div>
  );
}
