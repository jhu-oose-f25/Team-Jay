"use client";
import { Checkbox } from "@/components/ui/checkbox";
import { Button } from "@/components/ui/button";
import { CategorySlug } from "@/lib/types";
import { useFilterStore } from "@/lib/store";
import { ChevronDown } from "lucide-react";
import { useState } from "react";

const categories: { value: CategorySlug; label: string }[] = [
  { value: "music", label: "Music" },
  { value: "arts", label: "Arts" },
  { value: "volunteering", label: "Volunteering" },
  { value: "tech", label: "Tech" },
  { value: "social", label: "Social" },
  { value: "outdoors", label: "Outdoors" },
];

export default function CategorySelect() {
  const { categories: selectedCategories, setCategories } = useFilterStore();
  const [isOpen, setIsOpen] = useState(false);

  const handleCategoryToggle = (category: CategorySlug) => {
    const newCategories = selectedCategories.includes(category)
      ? selectedCategories.filter((c) => c !== category)
      : [...selectedCategories, category];
    setCategories(newCategories);
  };

  const selectedCount = selectedCategories.length;

  return (
    <div className="relative">
      <Button
        variant="outline"
        onClick={() => setIsOpen(!isOpen)}
        className="w-full justify-between rounded-xl"
        aria-expanded={isOpen}
        aria-haspopup="listbox"
      >
        <span>
          {selectedCount === 0
            ? "All Categories"
            : `${selectedCount} Categor${selectedCount === 1 ? "y" : "ies"}`}
        </span>
        <ChevronDown className={`h-4 w-4 transition-transform duration-200 ${isOpen ? "rotate-180" : ""}`} />
      </Button>

      {isOpen && (
        <div className="absolute top-full z-50 mt-2 w-full rounded-xl border bg-white p-2 shadow-lg">
          <div className="space-y-1">
            {categories.map((category) => (
              <div key={category.value} className="flex items-center space-x-2 rounded-lg p-2 hover:bg-neutral-50">
                <Checkbox
                  id={category.value}
                  checked={selectedCategories.includes(category.value)}
                  onCheckedChange={() => handleCategoryToggle(category.value)}
                />
                <label htmlFor={category.value} className="text-sm cursor-pointer flex-1">
                  {category.label}
                </label>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
