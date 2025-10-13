interface EmptyStateProps {
  title?: string;
  description?: string;
  emoji?: string;
}

export function EmptyState({ 
  title = "No events yet", 
  description = "Try adjusting filters or check back soon.",
  emoji = "🧭"
}: EmptyStateProps) {
  return (
    <div className="text-center py-16">
      <div className="text-6xl mb-4">{emoji}</div>
      <h3 className="text-xl font-display font-bold text-[var(--fg)] mb-2">
        {title}
      </h3>
      <p className="text-muted-foreground">
        {description}
      </p>
    </div>
  );
}
