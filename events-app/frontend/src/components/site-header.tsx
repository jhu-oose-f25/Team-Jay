'use client';

import { useState } from 'react';
import Link from 'next/link';
import { useRouter, usePathname } from 'next/navigation';
import { Button } from '@/components/ui/button';
import { Avatar, AvatarFallback } from '@/components/ui/avatar';
import { Input } from '@/components/ui/input';
import { Sheet, SheetContent, SheetTrigger } from '@/components/ui/sheet';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { Menu, Search, User, LogOut, LogIn, Calendar, Bookmark, Users, Clock } from 'lucide-react';
import { useSearch } from '@/contexts/search-context';
import { useProfile } from '@/contexts/profile-context';
import { useUser, useClerk } from '@clerk/nextjs';

export function SiteHeader() {
  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false);
  const { search, setSearch } = useSearch();
  const { profileId, profile, initializeProfile, clearProfile } = useProfile();
  const { user, isLoaded: isUserLoaded } = useUser();
  const { signOut } = useClerk();
  const router = useRouter();
  const pathname = usePathname();
  
  // Hide search bar on login and signup pages
  const isAuthPage = pathname.startsWith('/login') || pathname.startsWith('/signup');

  const getInitials = () => {
    // Only show initials if user is authenticated AND profile is loaded
    if (!profileId || !profile) return null;
    
    // Try to get initials from first_name and last_name
    if (profile.first_name && profile.last_name) {
      return `${profile.first_name[0]}${profile.last_name[0]}`.toUpperCase();
    }
    if (profile.first_name) {
      return profile.first_name[0].toUpperCase();
    }
    // Fall back to username
    if (profile.username) {
      return profile.username.substring(0, 2).toUpperCase();
    }
    // Fall back to email
    if (profile.email) {
      return profile.email.substring(0, 2).toUpperCase();
    }
    return null;
  };

  const handleLogout = async () => {
    try {
      // Sign out from Clerk
      await signOut();
    } catch (err) {
      console.error('Error signing out from Clerk:', err);
    }
    
    // Clear profile from context
    clearProfile();
    
    // Redirect to login
    router.push('/login');
    router.refresh();
  };

  const handleLogin = () => {
    router.push('/login');
  };

  return (
    <header className="sticky top-0 z-50 backdrop-blur supports-[backdrop-filter]:bg-white/70 border-b border-border/40">
      <div className="max-w-6xl mx-auto px-4 sm:px-6">
        <div className="flex items-center justify-between h-16">
          {/* Logo */}
          <div className="flex items-center space-x-2">
            <div className="text-2xl">🐝</div>
            <span className="font-display font-bold text-xl text-[var(--fg)]">
              Baltimore Buzz
            </span>
          </div>

          {/* Desktop Search - Hidden on auth pages */}
          {!isAuthPage && (
            <div className="hidden md:flex flex-1 max-w-md mx-8">
              <div className="relative w-full">
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-muted-foreground h-4 w-4" />
                <Input
                  placeholder="Search events, venues, vibes…"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  className="pl-10 bg-white/50 border-border/50 focus:bg-white focus:border-[var(--brand)] focus:ring-1 focus:ring-[var(--brand)]"
                />
              </div>
            </div>
          )}

          {/* Desktop Actions */}
          <div className="hidden md:flex items-center space-x-4">
            {!profileId && !(isUserLoaded && user) && (
              <Button variant="ghost" className="text-[var(--fg)] hover:bg-[var(--brand)]/10" asChild>
                <Link href="/signup">Create account</Link>
              </Button>
            )}
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <button className="outline-none focus:outline-none">
                  <Avatar className="h-8 w-8 cursor-pointer hover:ring-2 hover:ring-[var(--brand)] transition-all">
                    <AvatarFallback className="bg-[var(--brand)] text-white text-sm">
                      {(profileId || (isUserLoaded && user)) && getInitials() ? (
                        getInitials()
                      ) : (
                        <User className="h-4 w-4" />
                      )}
                    </AvatarFallback>
                  </Avatar>
                </button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="w-56">
                <DropdownMenuLabel>My Account</DropdownMenuLabel>
                <DropdownMenuSeparator />
                {(profileId || (isUserLoaded && user)) ? (
                  <>
                    <DropdownMenuItem asChild>
                      <Link href="/profile/collections" className="flex items-center cursor-pointer">
                        <Bookmark className="mr-2 h-4 w-4" />
                        My Collections
                      </Link>
                    </DropdownMenuItem>
                    <DropdownMenuItem asChild>
                      <Link href="/profile/future-events" className="flex items-center cursor-pointer">
                        <Calendar className="mr-2 h-4 w-4" />
                        Future Events
                      </Link>
                    </DropdownMenuItem>
                    <DropdownMenuItem asChild>
                      <Link href="/profile/past-events" className="flex items-center cursor-pointer">
                        <Clock className="mr-2 h-4 w-4" />
                        Past Events
                      </Link>
                    </DropdownMenuItem>
                    <DropdownMenuItem asChild>
                      <Link href="/profile/friends" className="flex items-center cursor-pointer">
                        <Users className="mr-2 h-4 w-4" />
                        Friends
                      </Link>
                    </DropdownMenuItem>
                    <DropdownMenuSeparator />
                    <DropdownMenuItem onClick={handleLogout} className="cursor-pointer">
                      <LogOut className="mr-2 h-4 w-4" />
                      Log Out
                    </DropdownMenuItem>
                  </>
                ) : (
                  <DropdownMenuItem onClick={handleLogin} className="cursor-pointer">
                    <LogIn className="mr-2 h-4 w-4" />
                    Log In
                  </DropdownMenuItem>
                )}
              </DropdownMenuContent>
            </DropdownMenu>
          </div>

          {/* Mobile Menu */}
          <div className="md:hidden">
            <Sheet open={isMobileMenuOpen} onOpenChange={setIsMobileMenuOpen}>
              <SheetTrigger asChild>
                <Button variant="ghost" size="sm" className="p-2">
                  <Menu className="h-5 w-5" />
                  <span className="sr-only">Open menu</span>
                </Button>
              </SheetTrigger>
              <SheetContent side="right" className="w-80">
                <div className="flex flex-col space-y-6 mt-6">
                  {/* Mobile Search - Hidden on auth pages */}
                  {!isAuthPage && (
                    <div className="relative">
                      <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-muted-foreground h-4 w-4" />
                      <Input
                        placeholder="Search events, venues, vibes…"
                        value={search}
                        onChange={(e) => setSearch(e.target.value)}
                        className="pl-10"
                      />
                    </div>
                  )}

                  {/* Mobile Actions */}
                  <div className="flex flex-col space-y-3">
                    {!profileId && !(isUserLoaded && user) && (
                      <Button variant="ghost" className="justify-start" asChild>
                        <Link href="/signup">Create account</Link>
                      </Button>
                    )}
                    {(profileId || (isUserLoaded && user)) ? (
                      <>
                        <Link href="/profile/collections" className="flex items-center px-2 py-1.5 text-sm hover:bg-accent rounded-sm">
                          <Bookmark className="mr-2 h-4 w-4" />
                          My Collections
                        </Link>
                        <Link href="/profile/future-events" className="flex items-center px-2 py-1.5 text-sm hover:bg-accent rounded-sm">
                          <Calendar className="mr-2 h-4 w-4" />
                          Future Events
                        </Link>
                        <Link href="/profile/past-events" className="flex items-center px-2 py-1.5 text-sm hover:bg-accent rounded-sm">
                          <Clock className="mr-2 h-4 w-4" />
                          Past Events
                        </Link>
                        <Link href="/profile/friends" className="flex items-center px-2 py-1.5 text-sm hover:bg-accent rounded-sm">
                          <Users className="mr-2 h-4 w-4" />
                          Friends
                        </Link>
                        <button onClick={handleLogout} className="flex items-center px-2 py-1.5 text-sm hover:bg-accent rounded-sm text-left">
                          <LogOut className="mr-2 h-4 w-4" />
                          Log Out
                        </button>
                      </>
                    ) : (
                      <button onClick={handleLogin} className="flex items-center px-2 py-1.5 text-sm hover:bg-accent rounded-sm text-left">
                        <LogIn className="mr-2 h-4 w-4" />
                        Log In
                      </button>
                    )}
                  </div>
                </div>
              </SheetContent>
            </Sheet>
          </div>
        </div>
      </div>
    </header>
  );
}
