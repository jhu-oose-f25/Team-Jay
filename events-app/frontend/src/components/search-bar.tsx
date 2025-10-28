"use client";

import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Search, MapPin } from "lucide-react";

interface SearchBarProps {
  value: string;
  onChange: (value: string) => void;
  onUseLocation?: () => void;
  placeholder?: string;
}

export function SearchBar({ 
  value, 
  onChange, 
  onUseLocation,
  placeholder = "Search events..." 
}: SearchBarProps) {
  return (
    <div className="flex gap-2 w-full">
      <div className="relative flex-1">
        <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
        <Input
          type="text"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={placeholder}
          className="pl-10 w-full"
        />
      </div>
      {onUseLocation && (
        <Button 
          onClick={onUseLocation} 
          variant="outline"
          className="flex items-center gap-2"
        >
          <MapPin className="h-4 w-4" />
          <span className="hidden sm:inline">Use my location</span>
        </Button>
      )}
    </div>
  );
}

