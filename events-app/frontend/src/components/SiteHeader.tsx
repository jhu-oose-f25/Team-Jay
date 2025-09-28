"use client";
import { Button } from "@/components/ui/button";
import { CalendarHeart } from "lucide-react";

export default function SiteHeader() {
  return (
    <header className="flex items-center justify-between py-4">
      <div className="flex items-center gap-2">
        <div className="inline-flex h-9 w-9 items-center justify-center rounded-2xl bg-brand-500 text-white shadow-sm">
          <CalendarHeart className="h-5 w-5" />
        </div>
        <span className="font-[var(--font-fredoka)] text-xl sm:text-2xl">CharmCity Events</span>
      </div>
      <Button variant="outline" className="rounded-xl">Sign in</Button>
    </header>
  );
}
