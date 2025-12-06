/**
 * Shared constants for Baltimore Events frontend
 * 
 * This file serves as a single source of truth for categories, emojis, 
 * noise levels, and other constants used across multiple components.
 * Following the DRY (Don't Repeat Yourself) principle.
 */

import { Category } from "@/types/event";

// ============================================================
// Categories
// ============================================================

export const CATEGORIES: Category[] = [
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

export const CATEGORY_EMOJIS: Record<string, string> = {
  Music: "🎵",
  "Arts & Theatre": "🎭",
  Arts: "🎭", // Backward compatibility
  Academic: "🎓",
  Sports: "⚽",
  Volunteering: "🤝",
  Tech: "💻",
  Social: "🗣️",
  Outdoors: "🌿",
  Film: "🎬",
  Food: "🍽️",
  Miscellaneous: "📋",
  Other: "⭐",
};

export const CATEGORY_GRADIENTS: Record<string, string> = {
  Music: "from-rose-100 via-pink-100 to-orange-100",
  "Arts & Theatre": "from-purple-100 via-violet-100 to-fuchsia-100",
  Arts: "from-purple-100 via-violet-100 to-fuchsia-100",
  Academic: "from-blue-100 via-indigo-100 to-cyan-100",
  Sports: "from-green-100 via-emerald-100 to-teal-100",
  Volunteering: "from-amber-100 via-yellow-100 to-orange-100",
  Tech: "from-blue-100 via-sky-100 to-cyan-100",
  Social: "from-amber-100 via-orange-100 to-rose-100",
  Outdoors: "from-green-100 via-lime-100 to-emerald-100",
  Film: "from-slate-100 via-gray-100 to-zinc-100",
  Food: "from-orange-100 via-red-100 to-rose-100",
  Miscellaneous: "from-gray-100 via-slate-100 to-zinc-100",
  Other: "from-gray-100 via-slate-100 to-zinc-100",
};

export const CATEGORY_COLORS: Record<string, string> = {
  Music: "bg-[var(--brand)]/10 text-[var(--brand)] border-[var(--brand)]/20",
  "Arts & Theatre": "bg-purple-100 text-purple-700 border-purple-200",
  Arts: "bg-purple-100 text-purple-700 border-purple-200",
  Academic: "bg-blue-100 text-blue-700 border-blue-200",
  Sports: "bg-green-100 text-green-700 border-green-200",
  Volunteering: "bg-[var(--mint)]/10 text-[var(--mint)] border-[var(--mint)]/20",
  Tech: "bg-blue-100 text-blue-700 border-blue-200",
  Social: "bg-[var(--accent)]/10 text-[var(--accent)] border-[var(--accent)]/20",
  Outdoors: "bg-green-100 text-green-700 border-green-200",
  Film: "bg-gray-100 text-gray-700 border-gray-200",
  Food: "bg-orange-100 text-orange-700 border-orange-200",
  Miscellaneous: "bg-gray-100 text-gray-700 border-gray-200",
  Other: "bg-gray-100 text-gray-700 border-gray-200",
};

// ============================================================
// Noise Levels
// ============================================================

export const NOISE_LEVELS = [
  {
    value: "quiet" as const,
    label: "Quiet",
    description: "Libraries, lectures, film screenings",
  },
  {
    value: "medium" as const,
    label: "Medium",
    description: "Theatre, cafes, networking events",
  },
  {
    value: "loud" as const,
    label: "Loud",
    description: "Concerts, sports, festivals",
  },
];

// ============================================================
// Group Types
// ============================================================

export const GROUP_TYPES = [
  {
    value: "big_group" as const,
    label: "Big Group",
    description: "Festivals, parades, large gatherings",
  },
  {
    value: "small_group" as const,
    label: "Small Group",
    description: "Workshops, classes, meetups",
  },
  {
    value: "family" as const,
    label: "Family",
    description: "Family-friendly, kids events",
  },
  {
    value: "date_night" as const,
    label: "Date Night",
    description: "Romantic events for couples",
  },
  {
    value: "solo" as const,
    label: "Solo",
    description: "Solo-friendly, exhibitions",
  },
];

