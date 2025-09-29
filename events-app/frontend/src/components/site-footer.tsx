import Link from 'next/link';

export function SiteFooter() {
  return (
    <footer className="border-t border-border/40 bg-white/50 mt-16">
      <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8">
        <div className="flex flex-col md:flex-row justify-between items-center space-y-4 md:space-y-0">
          <div className="flex items-center space-x-2">
            <div className="text-xl">🐝</div>
            <span className="font-display font-bold text-lg text-[var(--fg)]">
              Baltimore Buzz
            </span>
          </div>
          
          <nav className="flex space-x-6">
            <Link 
              href="/about" 
              className="text-sm text-muted-foreground hover:text-[var(--brand)] transition-colors"
            >
              About
            </Link>
            <Link 
              href="/accessibility" 
              className="text-sm text-muted-foreground hover:text-[var(--brand)] transition-colors"
            >
              Accessibility
            </Link>
            <Link 
              href="/contact" 
              className="text-sm text-muted-foreground hover:text-[var(--brand)] transition-colors"
            >
              Contact
            </Link>
          </nav>
        </div>
        
        <div className="mt-6 pt-6 border-t border-border/20 text-center">
          <p className="text-xs text-muted-foreground">
            © 2024 Baltimore Buzz. Discover amazing events in Baltimore.
          </p>
        </div>
      </div>
    </footer>
  );
}
