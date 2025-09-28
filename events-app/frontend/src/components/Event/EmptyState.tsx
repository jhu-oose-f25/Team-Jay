export default function EmptyState({
  title = "No matching events",
  subtitle = "Try different filters or broaden your distance.",
}: { title?: string; subtitle?: string }) {
  return (
    <div className="flex flex-col items-center justify-center rounded-2xl bg-white/70 p-10 text-center shadow-sm ring-1 ring-black/5">
      <div className="text-5xl">🎈</div>
      <h3 className="mt-3 text-lg font-medium">{title}</h3>
      <p className="mt-1 max-w-md text-sm text-neutral-600">{subtitle}</p>
    </div>
  );
}
