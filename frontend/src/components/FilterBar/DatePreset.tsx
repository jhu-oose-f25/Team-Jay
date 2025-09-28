"use client";
import { Button } from "@/components/ui/button";
import { DatePreset } from "@/lib/types";
import { useFilterStore } from "@/lib/store";

const datePresets: { value: DatePreset; label: string }[] = [
  { value: "today", label: "Today" },
  { value: "weekend", label: "Weekend" },
  { value: "next7", label: "Next 7" },
  { value: "all", label: "All" },
];

export default function DatePreset() {
  const { datePreset, setDatePreset } = useFilterStore();

  return (
    <div className="flex rounded-xl bg-neutral-100 p-1" role="tablist">
      {datePresets.map((preset) => (
        <Button
          key={preset.value}
          variant={datePreset === preset.value ? "default" : "ghost"}
          size="sm"
          onClick={() => setDatePreset(preset.value)}
          className={`flex-1 rounded-lg transition-all duration-200 ${
            datePreset === preset.value
              ? "bg-white text-neutral-900 shadow-sm"
              : "text-neutral-600 hover:bg-white/60"
          }`}
          aria-pressed={datePreset === preset.value}
          role="tab"
        >
          {preset.label}
        </Button>
      ))}
    </div>
  );
}
