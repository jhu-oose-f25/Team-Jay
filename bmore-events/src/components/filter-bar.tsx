'use client';

import { useState } from 'react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { Sheet, SheetContent, SheetTrigger } from '@/components/ui/sheet';
import { Checkbox } from '@/components/ui/checkbox';
import { Filter, X } from 'lucide-react';
import { Category } from '@/types/event';

export interface FilterBarProps {
  value: {
    datePreset?: 'Today' | 'This Weekend' | 'Next 7 Days' | 'All';
    categories?: Category[];
    distance?: 5 | 10 | 25 | 50;
  };
  onChange?: (next: FilterBarProps['value']) => void;
  onClear?: () => void;
}

const datePresets = [
  { value: 'Today', label: 'Today' },
  { value: 'This Weekend', label: 'This Weekend' },
  { value: 'Next 7 Days', label: 'Next 7 Days' },
  { value: 'All', label: 'All' }
];

const categories: Category[] = ['Music', 'Arts', 'Volunteering', 'Tech', 'Social', 'Outdoors', 'Other'];

const distances = [
  { value: 5, label: 'Within 5 mi' },
  { value: 10, label: 'Within 10 mi' },
  { value: 25, label: 'Within 25 mi' },
  { value: 50, label: 'Within 50 mi' }
];

// Category color mapping for themed badges
const getCategoryBadgeStyle = (category: Category) => {
  const colorMap: Record<Category, string> = {
    'Music': 'bg-[var(--brand)]/10 text-[var(--brand-700)] border-[var(--brand)]/20 hover:bg-[var(--brand)]/20',
    'Arts': 'bg-[var(--lavender)]/15 text-[#6b46c1] border-[var(--lavender)]/25 hover:bg-[var(--lavender)]/25',
    'Volunteering': 'bg-[var(--mint)]/15 text-[#059669] border-[var(--mint)]/25 hover:bg-[var(--mint)]/25',
    'Tech': 'bg-[#3b82f6]/10 text-[#1d4ed8] border-[#3b82f6]/20 hover:bg-[#3b82f6]/20',
    'Social': 'bg-[var(--accent)]/15 text-[#b8860b] border-[var(--accent)]/25 hover:bg-[var(--accent)]/25',
    'Outdoors': 'bg-[#10b981]/10 text-[#047857] border-[#10b981]/20 hover:bg-[#10b981]/20',
    'Other': 'bg-[var(--muted)]/10 text-[var(--muted)] border-[var(--muted)]/20 hover:bg-[var(--muted)]/20'
  };
  return colorMap[category];
};

export function FilterBar({ value, onChange, onClear }: FilterBarProps) {
  const [isMobileOpen, setIsMobileOpen] = useState(false);
  const [isCategoryOpen, setIsCategoryOpen] = useState(false);

  const handleDateChange = (datePreset: string) => {
    onChange?.({ ...value, datePreset: datePreset as FilterBarProps['value']['datePreset'] });
  };

  const handleCategoryToggle = (category: Category) => {
    const currentCategories = value.categories || [];
    const newCategories = currentCategories.includes(category)
      ? currentCategories.filter(c => c !== category)
      : [...currentCategories, category];
    onChange?.({ ...value, categories: newCategories });
  };

  const handleDistanceChange = (distance: string) => {
    onChange?.({ ...value, distance: parseInt(distance) as FilterBarProps['value']['distance'] });
  };

  const handleClear = () => {
    onClear?.();
  };

  const activeFiltersCount = (value.categories?.length || 0) +
    (value.datePreset && value.datePreset !== 'All' ? 1 : 0) +
    (value.distance ? 1 : 0);

  const FilterContent = () => (
    <div className="space-y-4">
      {/* Date Preset */}
      <div>
        <label className="text-sm font-medium text-[var(--fg)] mb-2 block">
          When
        </label>
        <Select value={value.datePreset || 'All'} onValueChange={handleDateChange}>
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
              {value.categories?.length ? `${value.categories.length} selected` : 'All categories'}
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
        <Select value={value.distance?.toString() || '25'} onValueChange={handleDistanceChange}>
          <SelectTrigger className="w-full">
            <SelectValue placeholder="Select distance" />
          </SelectTrigger>
          <SelectContent>
            {distances.map((distance) => (
              <SelectItem key={distance.value} value={distance.value.toString()}>
                {distance.label}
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
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-4">
          {/* Date Preset */}
          <div>
            <label className="text-sm font-medium text-[var(--fg)] mb-1 block">
              When
            </label>
            <Select value={value.datePreset || 'All'} onValueChange={handleDateChange}>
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
                  {value.categories?.length ? `${value.categories.length} selected` : 'All categories'}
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
            <label className="text-sm font-medium text-[var(--fg)] mb-1 block">
              Distance
            </label>
            <Select value={value.distance?.toString() || '25'} onValueChange={handleDistanceChange}>
              <SelectTrigger className="w-full">
                <SelectValue placeholder="Select distance" />
              </SelectTrigger>
              <SelectContent>
                {distances.map((distance) => (
                  <SelectItem key={distance.value} value={distance.value.toString()}>
                    {distance.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </div>

        {/* Active Filters */}
        {activeFiltersCount > 0 && (
          <div className="flex flex-wrap gap-2">
            {value.datePreset && value.datePreset !== 'All' && (
              <Badge
                className="text-xs bg-[#f59e0b]/10 text-[#d97706] border border-[#f59e0b]/20 hover:bg-[#f59e0b]/20 transition-colors"
              >
                {value.datePreset}
              </Badge>
            )}
            {value.categories?.map((category) => (
              <Badge
                key={category}
                className={`text-xs border transition-colors ${getCategoryBadgeStyle(category)}`}
              >
                {category}
              </Badge>
            ))}
            {value.distance && (
              <Badge
                className="text-xs bg-[var(--accent)]/20 text-[#b8860b] border border-[var(--accent)]/30 hover:bg-[var(--accent)]/30 transition-colors"
              >
                &lt;{value.distance} mi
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
                  <Badge variant="secondary" className="ml-2 h-5 w-5 rounded-full p-0 text-xs">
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
            {value.datePreset && value.datePreset !== 'All' && (
              <Badge
                className="text-xs bg-[#f59e0b]/10 text-[#d97706] border border-[#f59e0b]/20 hover:bg-[#f59e0b]/20 transition-colors"
              >
                {value.datePreset}
              </Badge>
            )}
            {value.categories?.map((category) => (
              <Badge
                key={category}
                className={`text-xs border transition-colors ${getCategoryBadgeStyle(category)}`}
              >
                {category}
              </Badge>
            ))}
            {value.distance && (
              <Badge
                className="text-xs bg-[var(--accent)]/20 text-[#b8860b] border border-[var(--accent)]/30 hover:bg-[var(--accent)]/30 transition-colors"
              >
                &lt;{value.distance} mi
              </Badge>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
