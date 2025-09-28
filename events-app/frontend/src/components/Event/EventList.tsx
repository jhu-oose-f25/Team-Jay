"use client";
import useSWR from "swr";
import { fetchEvents } from "@/lib/api";
import { useFilterStore } from "@/lib/store";
import EventCard from "./EventCard";
import EventListSkeleton from "./EventListSkeleton";
import EmptyState from "./EmptyState";
import { Button } from "@/components/ui/button";

export default function EventList() {
  const { datePreset, categories, distance, coords, page } = useFilterStore();
  const pageSize = 21;

  const { data, isLoading, error, mutate } = useSWR(
    ["events", datePreset, categories.join(","), distance, coords?.lat, coords?.lng, page, pageSize],
    () =>
      fetchEvents({
        datePreset,
        categories,
        distance: distance ?? undefined,
        lat: coords?.lat,
        lng: coords?.lng,
        page,
        pageSize,
      }),
    { keepPreviousData: true }
  );

  if (isLoading) return <EventListSkeleton />;
  if (error) return <EmptyState title="We couldn't load events" subtitle="Please try again." />;

  const items = data?.items ?? [];
  if (!items.length) return <EmptyState />;

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 xl:grid-cols-3">
        {items.map((e) => (
          <EventCard key={e.id} event={e} />
        ))}
      </div>

      {data?.hasNextPage && (
        <div className="flex justify-center">
          <Button
            onClick={() => useFilterStore.setState((s) => ({ page: (data.nextPage ?? s.page + 1) }))}
            className="rounded-xl"
            variant="outline"
          >
            Load more
          </Button>
        </div>
      )}
    </div>
  );
}
