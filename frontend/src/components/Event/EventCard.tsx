"use client";
import { motion } from "framer-motion";
import { Badge } from "@/components/ui/badge";
import { CalendarClock, MapPin, Info } from "lucide-react";
import { EventItem } from "@/lib/types";
import { formatDateRange } from "@/lib/format";
import Image from "next/image";
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip";

export default function EventCard({ event }: { event: EventItem }) {
  return (
    <motion.article
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      whileHover={{ y: -2 }}
      className="group overflow-hidden rounded-2xl bg-white shadow-sm ring-1 ring-black/5"
    >
      {/* Image header or gradient placeholder */}
      <div className="relative h-40 w-full">
        {event.thumbnailUrl ? (
          <Image
            src={event.thumbnailUrl}
            alt={event.title}
            fill
            className="object-cover"
            sizes="(max-width: 768px) 100vw, (max-width: 1200px) 50vw, 33vw"
          />
        ) : (
          <div className="h-full w-full bg-gradient-to-br from-brand-200 via-orange-100 to-sky-100" />
        )}
        <div className="absolute right-3 top-3 flex gap-1">
          {event.categorySlugs.slice(0, 2).map((c) => (
            <Badge key={c} variant="secondary" className="rounded-full bg-white/90 text-xs">
              {c}
            </Badge>
          ))}
        </div>
      </div>

      <div className="p-4">
        <div className="flex items-start justify-between gap-3">
          <h3 className="line-clamp-2 font-medium leading-snug">
            {event.title}
          </h3>

          {/* Why this */}
          {event.why && (
            <TooltipProvider>
              <Tooltip>
                <TooltipTrigger className="text-neutral-400 transition-colors hover:text-neutral-700">
                  <Info className="h-4 w-4" />
                </TooltipTrigger>
                <TooltipContent className="max-w-[220px] text-xs">
                  {event.why}
                </TooltipContent>
              </Tooltip>
            </TooltipProvider>
          )}
        </div>

        {/* Meta rows */}
        <div className="mt-2 space-y-1.5 text-sm text-neutral-700">
          <div className="flex items-center gap-2">
            <CalendarClock className="h-4 w-4 text-neutral-400" />
            <span>{formatDateRange(event.startAt, event.endAt)}</span>
          </div>
          {event.venue?.name && (
            <div className="flex items-center gap-2">
              <MapPin className="h-4 w-4 text-neutral-400" />
              <span className="truncate">{event.venue.name}</span>
            </div>
          )}
          {event.organizerName && (
            <p className="text-xs text-neutral-500">by {event.organizerName}</p>
          )}
        </div>

        {/* CTA area (future) */}
        {/* <div className="mt-3">
          <Button size="sm" className="rounded-xl">Details</Button>
        </div> */}
      </div>
    </motion.article>
  );
}
