import SiteHeader from "@/components/SiteHeader";
import FilterBar from "@/components/FilterBar/FilterBar";
import EventList from "@/components/Event/EventList";

export default function HomePage() {
  return (
    <>
      <SiteHeader />

      {/* Hero */}
      <section className="relative overflow-hidden rounded-3xl bg-white/70 p-6 sm:p-10 shadow-sm ring-1 ring-black/5">
        <div className="absolute -left-12 -top-16 h-56 w-56 rounded-full bg-brand-200/60 blur-3xl" />
        <div className="absolute -right-12 -bottom-20 h-56 w-56 rounded-full bg-sky-200/60 blur-3xl" />
        <h1 className="font-[var(--font-fredoka)] text-3xl sm:text-4xl">
          Discover <span className="text-brand-600">Amazing Events</span> in Baltimore
        </h1>
        <p className="mt-3 max-w-2xl text-sm sm:text-base text-neutral-600">
          Connect with your community through music, arts, volunteering, tech meetups, and more.
          Find events that match your interests and schedule.
        </p>
        <div className="mt-4 flex flex-wrap gap-2 text-xs text-neutral-600">
          <span className="rounded-full bg-neutral-100 px-3 py-1">100+ events</span>
          <span className="rounded-full bg-neutral-100 px-3 py-1">6 categories</span>
          <span className="rounded-full bg-neutral-100 px-3 py-1">Location aware</span>
        </div>
      </section>

      {/* Content area */}
      <div className="mt-8 grid grid-cols-1 gap-6 lg:grid-cols-[320px_1fr]">
        {/* Sticky filters on desktop */}
        <aside className="lg:sticky lg:top-6 lg:self-start">
          <FilterBar />
        </aside>

        <main>
          <EventList />
        </main>
      </div>
    </>
  );
}