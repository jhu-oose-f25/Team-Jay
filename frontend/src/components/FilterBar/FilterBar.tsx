"use client";
import DatePreset from "./DatePreset";
import CategorySelect from "./CategorySelect";
import DistanceSelect from "./DistanceSelect";
import ActiveChips from "./ActiveChips";
import { Button } from "@/components/ui/button";
import { useFilterStore } from "@/lib/store";
import { MapPin } from "lucide-react";

export default function FilterBar() {
  const reset = useFilterStore((s) => s.resetFilters);

  return (
    <div className="rounded-2xl bg-white/80 p-4 shadow-sm ring-1 ring-black/5 backdrop-blur">
      <h2 className="mb-2 font-[var(--font-fredoka)] text-lg">Filters</h2>

      <div className="space-y-4">
        <section>
          <p className="mb-1 text-xs font-medium text-neutral-600">When</p>
          <DatePreset />
        </section>

        <section>
          <p className="mb-1 text-xs font-medium text-neutral-600">Categories</p>
          <CategorySelect />
        </section>

        <section>
          <p className="mb-1 text-xs font-medium text-neutral-600">Distance</p>
          <DistanceSelect />
          <div className="mt-2 flex items-center gap-2 text-xs text-neutral-600">
            <MapPin className="h-4 w-4" />
            <span>Use your location for more accurate results</span>
          </div>
        </section>

        <ActiveChips />

        <div className="pt-1">
          <Button variant="ghost" className="text-sm" onClick={reset}>
            Clear all
          </Button>
        </div>
      </div>
    </div>
  );
}
