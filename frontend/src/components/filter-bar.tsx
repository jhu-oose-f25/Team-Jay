"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover";
import { Sheet, SheetContent, SheetTrigger } from "@/components/ui/sheet";
import { Checkbox } from "@/components/ui/checkbox";
import { Filter, X } from "lucide-react";
import { Category } from "@/types/event";

export type NoiseLevel = "quiet" | "medium" | "loud";
export type GroupType =
  | "big_group"
  | "small_group"
  | "family"
  | "date_night"
  | "solo";

export interface FilterBarProps {
  value: {
    datePreset?: "Today" | "This Weekend" | "Next 7 Days" | "All";
    categories?: Category[];
    noiseLevels?: NoiseLevel[];
    groupTypes?: GroupType[];
    distance?: 5 | 10 | 25 | 50 | undefined;
    rankBy?:
      | "score"
      | "date_asc"
      | "date_desc"
      | "distance"
      | "title_asc"
      | "title_desc";
    bookmarkedOnly?: boolean;
    friendsOnly?: boolean;
  };
  onChange?: (next: FilterBarProps["value"]) => void;
  onClear?: () => void;
}

const datePresets = [
  { value: "Today", label: "Today" },
  { value: "This Weekend", label: "This Weekend" },
  { value: "Next 7 Days", label: "Next 7 Days" },
  { value: "All", label: "All" },
];

const categories: Category[] = [
  "Music",
  "Arts & Theatre",
  "Social",
  "Sports",
  "Academic",
  "Film",
  "Tech",
  "Volunteering",
  "Outdoors",
  "Food",
  "Other",
];

const noiseLevels: {
  value: NoiseLevel;
  label: string;

  description: string;
}[] = [
  {
    value: "quiet",
    label: "Quiet",

    description: "Libraries, lectures, film screenings",
  },
  {
    value: "medium",
    label: "Medium",

    description: "Theatre, cafes, networking events",
  },
  {
    value: "loud",
    label: "Loud",

    description: "Concerts, sports, festivals",
  },
];

const groupTypes: {
  value: GroupType;
  label: string;
  description: string;
}[] = [
  {
    value: "big_group",
    label: "Big Group",
    description: "Festivals, parades, large gatherings",
  },
  {
    value: "small_group",
    label: "Small Group",
    description: "Workshops, classes, meetups",
  },
  {
    value: "family",
    label: "Family",
    description: "Family-friendly, kids events",
  },
  {
    value: "date_night",
    label: "Date Night",
    description: "Romantic events for couples",
  },
  {
    value: "solo",
    label: "Solo",
    description: "Solo-friendly, exhibitions",
  },
];

const rankingOptions = [
  {
    value: "score",
    label: "Recommended",
    description: "AI-powered recommendations",
  },
  {
    value: "date_asc",
    label: "Date (Earliest First)",
    description: "Events starting soon",
  },
  {
    value: "date_desc",
    label: "Date (Latest First)",
    description: "Events starting later",
  },
  {
    value: "distance",
    label: "Distance (Closest First)",
    description: "Nearby events first",
  },
  {
    value: "title_asc",
    label: "Name (A-Z)",
    description: "Alphabetical order",
  },
  {
    value: "title_desc",
    label: "Name (Z-A)",
    description: "Reverse alphabetical",
  },
];

const distances = [
  { value: undefined, label: "All distances" },
  { value: 5, label: "Within 5 mi" },
  { value: 10, label: "Within 10 mi" },
  { value: 25, label: "Within 25 mi" },
  { value: 50, label: "Within 50 mi" },
];

// Category color mapping for themed badges
const getCategoryBadgeStyle = (category: Category | "Arts") => {
  const colorMap: Record<Category, string> = {
    Music:
      "bg-[var(--brand)]/10 text-[var(--brand-700)] border-[var(--brand)]/20 hover:bg-[var(--brand)]/20",
    "Arts & Theatre": "bg-purple-100 text-purple-700 border-purple-200 hover:bg-purple-200",
    Social:
      "bg-[var(--accent)]/15 text-[#b8860b] border-[var(--accent)]/25 hover:bg-[var(--accent)]/25",
    Sports:
      "bg-[#10b981]/10 text-[#047857] border-[#10b981]/20 hover:bg-[#10b981]/20",
    Academic:
      "bg-[#3b82f6]/10 text-[#1d4ed8] border-[#3b82f6]/20 hover:bg-[#3b82f6]/20",
    Film: "bg-[#dc2626]/10 text-[#b91c1c] border-[#dc2626]/20 hover:bg-[#dc2626]/20",
    Tech: "bg-[#059669]/10 text-[#047857] border-[#059669]/20 hover:bg-[#059669]/20",
    Volunteering:
      "bg-[#7c3aed]/10 text-[#6d28d9] border-[#7c3aed]/20 hover:bg-[#7c3aed]/20",
    Outdoors:
      "bg-[#16a34a]/10 text-[#15803d] border-[#16a34a]/20 hover:bg-[#16a34a]/20",
    Food: "bg-[#ea580c]/10 text-[#c2410c] border-[#ea580c]/20 hover:bg-[#ea580c]/20",
    Other:
      "bg-[var(--muted)]/10 text-[var(--muted)] border-[var(--muted)]/20 hover:bg-[var(--muted)]/20",
  };
  const normalizedCategory: Category =
    category === "Arts" ? "Arts & Theatre" : category;
  return colorMap[normalizedCategory] ?? colorMap.Other;
};

// Date preset color mapping
const getDatePresetBadgeStyle = (datePreset: string) => {
  const colorMap: Record<string, string> = {
    Today:
      "bg-[#f59e0b]/10 text-[#d97706] border-[#f59e0b]/20 hover:bg-[#f59e0b]/20",
    "This Weekend":
      "bg-[#8b5cf6]/10 text-[#7c3aed] border-[#8b5cf6]/20 hover:bg-[#8b5cf6]/20",
    "Next 7 Days":
      "bg-[#06b6d4]/10 text-[#0891b2] border-[#06b6d4]/20 hover:bg-[#06b6d4]/20",
  };
  return (
    colorMap[datePreset] ||
    "bg-[#f59e0b]/10 text-[#d97706] border-[#f59e0b]/20 hover:bg-[#f59e0b]/20"
  );
};

// Distance color mapping
const getDistanceBadgeStyle = (distance: number) => {
  const colorMap: Record<number, string> = {
    5: "bg-[#ef4444]/10 text-[#dc2626] border-[#ef4444]/20 hover:bg-[#ef4444]/20",
    10: "bg-[#f97316]/10 text-[#ea580c] border-[#f97316]/20 hover:bg-[#f97316]/20",
    25: "bg-[#eab308]/10 text-[#ca8a04] border-[#eab308]/20 hover:bg-[#eab308]/20",
    50: "bg-[#22c55e]/10 text-[#16a34a] border-[#22c55e]/20 hover:bg-[#22c55e]/20",
  };
  return (
    colorMap[distance] ||
    "bg-[var(--accent)]/20 text-[#b8860b] border-[var(--accent)]/30 hover:bg-[var(--accent)]/30"
  );
};

export function FilterBar({ value, onChange, onClear }: FilterBarProps) {
  const [isMobileOpen, setIsMobileOpen] = useState(false);
  const [isCategoryOpen, setIsCategoryOpen] = useState(false);
  const [isNoiseLevelOpen, setIsNoiseLevelOpen] = useState(false);
  const [isGroupTypeOpen, setIsGroupTypeOpen] = useState(false);

  const handleDateChange = (datePreset: string) => {
    onChange?.({
      ...value,
      datePreset: datePreset as FilterBarProps["value"]["datePreset"],
    });
  };

  const handleCategoryToggle = (category: Category) => {
    const currentCategories = value.categories || [];
    const newCategories = currentCategories.includes(category)
      ? currentCategories.filter((c) => c !== category)
      : [...currentCategories, category];
    onChange?.({ ...value, categories: newCategories });
  };

  const handleNoiseLevelToggle = (noiseLevel: NoiseLevel) => {
    const currentNoiseLevels = value.noiseLevels || [];
    const newNoiseLevels = currentNoiseLevels.includes(noiseLevel)
      ? currentNoiseLevels.filter((n) => n !== noiseLevel)
      : [...currentNoiseLevels, noiseLevel];
    onChange?.({ ...value, noiseLevels: newNoiseLevels });
  };

  const handleGroupTypeToggle = (groupType: GroupType) => {
    const currentGroupTypes = value.groupTypes || [];
    const newGroupTypes = currentGroupTypes.includes(groupType)
      ? currentGroupTypes.filter((g) => g !== groupType)
      : [...currentGroupTypes, groupType];
    onChange?.({ ...value, groupTypes: newGroupTypes });
  };

  const handleDistanceChange = (distance: string) => {
    const distanceValue =
      distance === "undefined"
        ? undefined
        : (parseInt(distance) as FilterBarProps["value"]["distance"]);
    onChange?.({ ...value, distance: distanceValue });
  };

  const handleClear = () => {
    onClear?.();
  };

  const activeFiltersCount =
    (value.categories?.length || 0) +
    (value.noiseLevels?.length || 0) +
    (value.groupTypes?.length || 0) +
    (value.datePreset && value.datePreset !== "All" ? 1 : 0) +
    (value.distance ? 1 : 0) +
    (value.rankBy && value.rankBy !== "score" ? 1 : 0) +
    (value.bookmarkedOnly ? 1 : 0) +
    (value.friendsOnly ? 1 : 0);

  const FilterContent = () => (
    <div className="space-y-4">
      {/* Favorites Only */}
      <div className="flex items-center space-x-2">
        <Checkbox
          id="bookmarked-only-mobile"
          checked={value.bookmarkedOnly || false}
          onCheckedChange={(checked) =>
            onChange?.({ ...value, bookmarkedOnly: checked as boolean })
          }
        />
        <label
          htmlFor="bookmarked-only-mobile"
          className="text-sm font-medium text-[var(--fg)] cursor-pointer"
        >
          ⭐ Show Favorites Only
        </label>
      </div>

      {/* Friends going */}
      <div className="flex items-center space-x-2">
        <Checkbox
          id="friends-only-mobile"
          checked={value.friendsOnly || false}
          onCheckedChange={(checked) =>
            onChange?.({ ...value, friendsOnly: checked as boolean })
          }
        />
        <label
          htmlFor="friends-only-mobile"
          className="text-sm font-medium text-[var(--fg)] cursor-pointer"
        >
          👥 Friends are going
        </label>
      </div>

      {/* Date Preset */}
      <div>
        <label className="text-sm font-medium text-[var(--fg)] mb-2 block">
          When
        </label>
        <Select
          value={value.datePreset || "All"}
          onValueChange={handleDateChange}
        >
          <SelectTrigger className="w-full">
            <SelectValue placeholder="Select date range" />
          </SelectTrigger>
          <SelectContent>
            {datePresets.map((preset) => (
              <SelectItem key={preset.value} value={preset.value}>
                {preset.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {/* Categories */}
      <div>
        <label className="text-sm font-medium text-[var(--fg)] mb-2 block">
          Categories
        </label>
        <Popover open={isCategoryOpen} onOpenChange={setIsCategoryOpen}>
          <PopoverTrigger asChild>
            <Button variant="outline" className="w-full justify-between">
              {value.categories?.length
                ? `${value.categories.length} selected`
                : "All categories"}
            </Button>
          </PopoverTrigger>
          <PopoverContent className="w-64">
            <div className="space-y-2">
              {categories.map((category) => (
                <div key={category} className="flex items-center space-x-2">
                  <Checkbox
                    id={category}
                    checked={value.categories?.includes(category) || false}
                    onCheckedChange={() => handleCategoryToggle(category)}
                  />
                  <label
                    htmlFor={category}
                    className="text-sm font-medium leading-none peer-disabled:cursor-not-allowed peer-disabled:opacity-70"
                  >
                    {category}
                  </label>
                </div>
              ))}
            </div>
          </PopoverContent>
        </Popover>
      </div>

      {/* Distance */}
      <div>
        <label className="text-sm font-medium text-[var(--fg)] mb-2 block">
          Distance
        </label>
        <Select
          value={value.distance?.toString() || undefined}
          onValueChange={handleDistanceChange}
        >
          <SelectTrigger className="w-full">
            <SelectValue placeholder="Select distance" />
          </SelectTrigger>
          <SelectContent>
            {distances.map((distance) => (
              <SelectItem
                key={distance.value || "undefined"}
                value={distance.value?.toString() || "undefined"}
              >
                {distance.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {/* Ranking */}
      <div>
        <label className="text-sm font-medium text-[var(--fg)] mb-2 block">
          Sort by
        </label>
        <Select
          value={value.rankBy || "score"}
          onValueChange={(rankBy) =>
            onChange?.({
              ...value,
              rankBy: rankBy as FilterBarProps["value"]["rankBy"],
            })
          }
        >
          <SelectTrigger className="w-full">
            <SelectValue placeholder="Select ranking" />
          </SelectTrigger>
          <SelectContent className="min-w-[200px]">
            {rankingOptions.map((option) => (
              <SelectItem
                key={option.value}
                value={option.value}
                className="text-left justify-start cursor-pointer"
              >
                <span className="text-left font-normal">{option.label}</span>
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {/* Clear Button */}
      {activeFiltersCount > 0 && (
        <Button
          variant="ghost"
          onClick={handleClear}
          className="w-full text-muted-foreground hover:text-[var(--brand)]"
        >
          <X className="w-4 h-4 mr-2" />
          Clear filters
        </Button>
      )}
    </div>
  );

  return (
    <div className="bg-white/50 backdrop-blur-sm border border-border/50 rounded-card p-4 mb-8">
      {/* Desktop Layout */}
      <div className="hidden md:block">
        {/* Favorites Only Checkbox */}
        <div className="mb-2 flex items-center space-x-2">
          <Checkbox
            id="bookmarked-only"
            checked={value.bookmarkedOnly || false}
            onCheckedChange={(checked) =>
              onChange?.({ ...value, bookmarkedOnly: checked as boolean })
            }
          />
          <label
            htmlFor="bookmarked-only"
            className="text-sm font-medium text-[var(--fg)] cursor-pointer"
          >
            ⭐ Show Favorites Only
          </label>
        </div>

        {/* Friends going */}
        <div className="mb-4 flex items-center space-x-2">
          <Checkbox
            id="friends-only"
            checked={value.friendsOnly || false}
            onCheckedChange={(checked) =>
              onChange?.({ ...value, friendsOnly: checked as boolean })
            }
          />
          <label
            htmlFor="friends-only"
            className="text-sm font-medium text-[var(--fg)] cursor-pointer"
          >
            👥 Friends are going
          </label>
        </div>
        
        <div className="grid grid-cols-1 sm:grid-cols-4 gap-4 mb-4">
          {/* Date Preset */}
          <div>
            <label className="text-sm font-medium text-[var(--fg)] mb-1 block">
              When
            </label>
            <Select
              value={value.datePreset || "All"}
              onValueChange={handleDateChange}
            >
              <SelectTrigger className="w-full">
                <SelectValue placeholder="Select date range" />
              </SelectTrigger>
              <SelectContent>
                {datePresets.map((preset) => (
                  <SelectItem key={preset.value} value={preset.value}>
                    {preset.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          {/* Categories */}
          <div>
            <label className="text-sm font-medium text-[var(--fg)] mb-1 block">
              Categories
            </label>
            <Popover open={isCategoryOpen} onOpenChange={setIsCategoryOpen}>
              <PopoverTrigger asChild>
                <Button variant="outline" className="w-full justify-between">
                  {value.categories?.length
                    ? `${value.categories.length} selected`
                    : "All categories"}
                </Button>
              </PopoverTrigger>
              <PopoverContent className="w-64">
                <div className="space-y-2">
                  {categories.map((category) => (
                    <div key={category} className="flex items-center space-x-2">
                      <Checkbox
                        id={category}
                        checked={value.categories?.includes(category) || false}
                        onCheckedChange={() => handleCategoryToggle(category)}
                      />
                      <label
                        htmlFor={category}
                        className="text-sm font-medium leading-none peer-disabled:cursor-not-allowed peer-disabled:opacity-70"
                      >
                        {category}
                      </label>
                    </div>
                  ))}
                </div>
              </PopoverContent>
            </Popover>
          </div>

          {/* Noise Level */}
          <div>
            <label className="text-sm font-medium text-[var(--fg)] mb-1 block">
              Noise Level
            </label>
            <Popover open={isNoiseLevelOpen} onOpenChange={setIsNoiseLevelOpen}>
              <PopoverTrigger asChild>
                <Button variant="outline" className="w-full justify-between">
                  {value.noiseLevels?.length
                    ? `${value.noiseLevels.length} selected`
                    : "All noise levels"}
                </Button>
              </PopoverTrigger>
              <PopoverContent className="w-80">
                <div className="space-y-2">
                  {noiseLevels.map((level) => (
                    <div
                      key={level.value}
                      className="flex items-center space-x-2 p-2 rounded-md hover:bg-[var(--muted)]/5 cursor-pointer"
                      onClick={() => handleNoiseLevelToggle(level.value)}
                    >
                      <Checkbox
                        id={level.value}
                        checked={
                          value.noiseLevels?.includes(level.value) || false
                        }
                        onCheckedChange={() =>
                          handleNoiseLevelToggle(level.value)
                        }
                      />
                      <label
                        htmlFor={level.value}
                        className="flex-1 text-sm font-medium leading-none peer-disabled:cursor-not-allowed peer-disabled:opacity-70 cursor-pointer"
                      >
                        <div className="flex items-center gap-2">
                          <div>
                            <div>{level.label}</div>
                            <div className="text-xs text-[var(--muted)] font-normal">
                              {level.description}
                            </div>
                          </div>
                        </div>
                      </label>
                    </div>
                  ))}
                </div>
              </PopoverContent>
            </Popover>
          </div>

          {/* Group Type */}
          <div>
            <label className="text-sm font-medium text-[var(--fg)] mb-1 block">
              Group Type
            </label>
            <Popover open={isGroupTypeOpen} onOpenChange={setIsGroupTypeOpen}>
              <PopoverTrigger asChild>
                <Button variant="outline" className="w-full justify-between">
                  {value.groupTypes?.length
                    ? `${value.groupTypes.length} selected`
                    : "All group types"}
                </Button>
              </PopoverTrigger>
              <PopoverContent className="w-80">
                <div className="space-y-2">
                  {groupTypes.map((type) => (
                    <div
                      key={type.value}
                      className="flex items-center space-x-2 p-2 rounded-md hover:bg-[var(--muted)]/5 cursor-pointer"
                      onClick={() => handleGroupTypeToggle(type.value)}
                    >
                      <Checkbox
                        id={type.value}
                        checked={
                          value.groupTypes?.includes(type.value) || false
                        }
                        onCheckedChange={() =>
                          handleGroupTypeToggle(type.value)
                        }
                      />
                      <label
                        htmlFor={type.value}
                        className="flex-1 text-sm font-medium leading-none peer-disabled:cursor-not-allowed peer-disabled:opacity-70 cursor-pointer"
                      >
                        <div className="flex items-center gap-2">
                          <div>
                            <div>{type.label}</div>
                            <div className="text-xs text-[var(--muted)] font-normal">
                              {type.description}
                            </div>
                          </div>
                        </div>
                      </label>
                    </div>
                  ))}
                </div>
              </PopoverContent>
            </Popover>
          </div>

          {/* Distance */}
          <div>
            <label className="text-sm font-medium text-[var(--fg)] mb-1 block">
              Distance
            </label>
            <Select
              value={value.distance?.toString() || "undefined"}
              onValueChange={handleDistanceChange}
            >
              <SelectTrigger className="w-full">
                <SelectValue placeholder="Select distance" />
              </SelectTrigger>
              <SelectContent>
                {distances.map((distance) => (
                  <SelectItem
                    key={distance.value || "undefined"}
                    value={distance.value?.toString() || "undefined"}
                  >
                    {distance.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          {/* Ranking */}
          <div>
            <label className="text-sm font-medium text-[var(--fg)] mb-1 block">
              Sort by
            </label>
            <Select
              value={value.rankBy || "score"}
              onValueChange={(rankBy) =>
                onChange?.({
                  ...value,
                  rankBy: rankBy as FilterBarProps["value"]["rankBy"],
                })
              }
            >
              <SelectTrigger className="w-full">
                <SelectValue placeholder="Select ranking" />
              </SelectTrigger>
              <SelectContent>
                {rankingOptions.map((option) => (
                  <SelectItem key={option.value} value={option.value}>
                    <div className="flex flex-col">
                      <span className="font-medium">{option.label}</span>
                      <span className="text-xs text-muted-foreground">
                        {option.description}
                      </span>
                    </div>
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </div>

        {/* Active Filters */}
        {activeFiltersCount > 0 && (
          <div className="flex flex-wrap gap-2">
            {value.bookmarkedOnly && (
              <Badge className="text-xs border transition-colors bg-[var(--brand)]/10 text-[var(--brand-700)] border-[var(--brand)]/20 hover:bg-[var(--brand)]/20">
                ⭐ Favorites Only
              </Badge>
            )}
            {value.friendsOnly && (
              <Badge className="text-xs border transition-colors bg-blue-100 text-blue-700 border-blue-200 hover:bg-blue-200">
                👥 Friends going
              </Badge>
            )}
            {value.friendsOnly && (
              <Badge className="text-xs border transition-colors bg-blue-100 text-blue-700 border-blue-200 hover:bg-blue-200">
                👥 Friends going
              </Badge>
            )}
            {value.datePreset && value.datePreset !== "All" && (
              <Badge
                className={`text-xs border transition-colors ${getDatePresetBadgeStyle(
                  value.datePreset
                )}`}
              >
                {value.datePreset}
              </Badge>
            )}
            {value.categories?.map((category) => (
              <Badge
                key={category}
                className={`text-xs border transition-colors ${getCategoryBadgeStyle(
                  category
                )}`}
              >
                {category}
              </Badge>
            ))}
            {value.distance && (
              <Badge
                className={`text-xs border transition-colors ${getDistanceBadgeStyle(
                  value.distance
                )}`}
              >
                &lt;{value.distance} mi
              </Badge>
            )}
            {value.rankBy && value.rankBy !== "score" && (
              <Badge className="text-xs border transition-colors bg-purple-50 text-purple-700 border-purple-200 hover:bg-purple-100">
                Sort:{" "}
                {rankingOptions.find((opt) => opt.value === value.rankBy)
                  ?.label || value.rankBy}
              </Badge>
            )}
            <Button
              variant="ghost"
              size="sm"
              onClick={handleClear}
              className="text-muted-foreground hover:text-[var(--brand)] h-6 px-2"
            >
              <X className="w-3 h-3 mr-1" />
              Clear
            </Button>
          </div>
        )}
      </div>

      {/* Mobile Layout */}
      <div className="md:hidden">
        <div className="flex items-center justify-between mb-4">
          <h3 className="font-display font-bold text-lg text-[var(--fg)]">
            Filters
          </h3>
          <Sheet open={isMobileOpen} onOpenChange={setIsMobileOpen}>
            <SheetTrigger asChild>
              <Button variant="outline" size="sm">
                <Filter className="w-4 h-4 mr-2" />
                Filters
                {activeFiltersCount > 0 && (
                  <Badge
                    variant="secondary"
                    className="ml-2 h-5 w-5 rounded-full p-0 text-xs"
                  >
                    {activeFiltersCount}
                  </Badge>
                )}
              </Button>
            </SheetTrigger>
            <SheetContent side="bottom" className="h-[80vh]">
              <div className="mt-6">
                <FilterContent />
              </div>
            </SheetContent>
          </Sheet>
        </div>

        {/* Active Filters Display */}
        {activeFiltersCount > 0 && (
          <div className="flex flex-wrap gap-2">
            {value.bookmarkedOnly && (
              <Badge className="text-xs border transition-colors bg-[var(--brand)]/10 text-[var(--brand-700)] border-[var(--brand)]/20 hover:bg-[var(--brand)]/20">
                ⭐ Favorites Only
              </Badge>
            )}
            {value.datePreset && value.datePreset !== "All" && (
              <Badge
                className={`text-xs border transition-colors ${getDatePresetBadgeStyle(
                  value.datePreset
                )}`}
              >
                {value.datePreset}
              </Badge>
            )}
            {value.categories?.map((category) => (
              <Badge
                key={category}
                className={`text-xs border transition-colors ${getCategoryBadgeStyle(
                  category
                )}`}
              >
                {category}
              </Badge>
            ))}
            {value.distance && (
              <Badge
                className={`text-xs border transition-colors ${getDistanceBadgeStyle(
                  value.distance
                )}`}
              >
                &lt;{value.distance} mi
              </Badge>
            )}
            {value.rankBy && value.rankBy !== "score" && (
              <Badge className="text-xs border transition-colors bg-purple-50 text-purple-700 border-purple-200 hover:bg-purple-100">
                Sort:{" "}
                {rankingOptions.find((opt) => opt.value === value.rankBy)
                  ?.label || value.rankBy}
              </Badge>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
