'use client';

import { useEffect, useState } from 'react';
import { useProfile } from '@/contexts/profile-context';
import { getUserActivity } from '@/lib/api';
import { EventCard } from '@/components/event-card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Calendar, CalendarCheck, CheckCircle, Loader2, AlertCircle } from 'lucide-react';
import Link from 'next/link';

export default function MyEventsPage() {
  const { profileId } = useProfile();
  const [activity, setActivity] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (profileId) {
      setLoading(true);
      setError(null);
      getUserActivity(profileId)
        .then(setActivity)
        .catch((err) => {
          console.error('Failed to load activity:', err);
          setError('Failed to load your events. Please try again later.');
        })
        .finally(() => setLoading(false));
    } else {
      setLoading(false);
    }
  }, [profileId]);

  if (loading) {
    return (
      <div className="container mx-auto p-6">
        <div className="flex items-center justify-center min-h-[400px]">
          <div className="text-center">
            <Loader2 className="w-12 h-12 animate-spin text-[var(--brand)] mx-auto mb-4" />
            <p className="text-muted-foreground">Loading your events...</p>
          </div>
        </div>
      </div>
    );
  }

  if (!profileId) {
    return (
      <div className="container mx-auto p-6">
        <Card className="max-w-md mx-auto mt-12">
          <CardHeader>
            <CardTitle>Login Required</CardTitle>
            <CardDescription>
              Please log in to view your events and RSVPs.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Link 
              href="/login" 
              className="inline-flex items-center justify-center rounded-md bg-[var(--brand)] px-4 py-2 text-white hover:bg-[var(--brand)]/90 transition-colors"
            >
              Go to Login
            </Link>
          </CardContent>
        </Card>
      </div>
    );
  }

  if (error) {
    return (
      <div className="container mx-auto p-6">
        <Card className="max-w-md mx-auto mt-12 border-red-200 bg-red-50">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-red-900">
              <AlertCircle className="w-5 h-5" />
              Error Loading Events
            </CardTitle>
            <CardDescription className="text-red-600">
              {error}
            </CardDescription>
          </CardHeader>
        </Card>
      </div>
    );
  }

  const interestedCount = activity?.interested?.length || 0;
  const attendingCount = activity?.attending?.length || 0;
  const attendedCount = activity?.attended?.length || 0;
  const totalCount = interestedCount + attendingCount + attendedCount;

  return (
    <div className="container mx-auto p-6">
      <div className="mb-8">
        <h1 className="text-4xl font-bold text-[var(--fg)] mb-2">My Events</h1>
        <p className="text-muted-foreground">
          Manage your event interests, RSVPs, and attendance history
        </p>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-muted-foreground">Interested</p>
                <p className="text-3xl font-bold text-yellow-600">{interestedCount}</p>
              </div>
              <Calendar className="w-8 h-8 text-yellow-600" />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-muted-foreground">Attending</p>
                <p className="text-3xl font-bold text-green-600">{attendingCount}</p>
              </div>
              <CalendarCheck className="w-8 h-8 text-green-600" />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-muted-foreground">Attended</p>
                <p className="text-3xl font-bold text-blue-600">{attendedCount}</p>
              </div>
              <CheckCircle className="w-8 h-8 text-blue-600" />
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Events Tabs */}
      <Tabs defaultValue="attending" className="w-full">
        <TabsList className="grid w-full max-w-md grid-cols-3">
          <TabsTrigger value="interested" className="flex items-center gap-2">
            <Calendar className="w-4 h-4" />
            <span>Interested</span>
            {interestedCount > 0 && (
              <span className="ml-1 rounded-full bg-yellow-100 text-yellow-700 px-2 py-0.5 text-xs font-medium">
                {interestedCount}
              </span>
            )}
          </TabsTrigger>
          <TabsTrigger value="attending" className="flex items-center gap-2">
            <CalendarCheck className="w-4 h-4" />
            <span>Attending</span>
            {attendingCount > 0 && (
              <span className="ml-1 rounded-full bg-green-100 text-green-700 px-2 py-0.5 text-xs font-medium">
                {attendingCount}
              </span>
            )}
          </TabsTrigger>
          <TabsTrigger value="attended" className="flex items-center gap-2">
            <CheckCircle className="w-4 h-4" />
            <span>Attended</span>
            {attendedCount > 0 && (
              <span className="ml-1 rounded-full bg-blue-100 text-blue-700 px-2 py-0.5 text-xs font-medium">
                {attendedCount}
              </span>
            )}
          </TabsTrigger>
        </TabsList>

        <TabsContent value="interested" className="mt-6">
          {interestedCount > 0 ? (
            <>
              <div className="mb-4">
                <h2 className="text-xl font-semibold text-[var(--fg)]">
                  Events You&apos;re Interested In
                </h2>
                <p className="text-sm text-muted-foreground">
                  {interestedCount} {interestedCount === 1 ? 'event' : 'events'} you&apos;ve marked as interested
                </p>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {activity?.interested?.map((event: any) => (
                  <EventCard key={event.id} event={event} />
                ))}
              </div>
            </>
          ) : (
            <Card>
              <CardContent className="pt-6 text-center">
                <Calendar className="w-12 h-12 text-muted-foreground mx-auto mb-4" />
                <h3 className="text-lg font-semibold mb-2">No interested events yet</h3>
                <p className="text-muted-foreground mb-4">
                  Start exploring events and mark ones you&apos;re interested in!
                </p>
                <Link
                  href="/"
                  className="inline-flex items-center justify-center rounded-md bg-[var(--brand)] px-4 py-2 text-white hover:bg-[var(--brand)]/90 transition-colors"
                >
                  Discover Events
                </Link>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        <TabsContent value="attending" className="mt-6">
          {attendingCount > 0 ? (
            <>
              <div className="mb-4">
                <h2 className="text-xl font-semibold text-[var(--fg)]">
                  Events You&apos;re Attending
                </h2>
                <p className="text-sm text-muted-foreground">
                  {attendingCount} {attendingCount === 1 ? 'event' : 'events'} you&apos;ve RSVP&apos;d to
                </p>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {activity?.attending?.map((event: any) => (
                  <EventCard key={event.id} event={event} />
                ))}
              </div>
            </>
          ) : (
            <Card>
              <CardContent className="pt-6 text-center">
                <CalendarCheck className="w-12 h-12 text-muted-foreground mx-auto mb-4" />
                <h3 className="text-lg font-semibold mb-2">No RSVPs yet</h3>
                <p className="text-muted-foreground mb-4">
                  RSVP to events you plan to attend and they&apos;ll show up here.
                </p>
                <Link
                  href="/"
                  className="inline-flex items-center justify-center rounded-md bg-[var(--brand)] px-4 py-2 text-white hover:bg-[var(--brand)]/90 transition-colors"
                >
                  Browse Events
                </Link>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        <TabsContent value="attended" className="mt-6">
          {attendedCount > 0 ? (
            <>
              <div className="mb-4">
                <h2 className="text-xl font-semibold text-[var(--fg)]">
                  Events You&apos;ve Attended
                </h2>
                <p className="text-sm text-muted-foreground">
                  {attendedCount} {attendedCount === 1 ? 'event' : 'events'} in your history
                </p>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {activity?.attended?.map((event: any) => (
                  <EventCard key={event.id} event={event} />
                ))}
              </div>
            </>
          ) : (
            <Card>
              <CardContent className="pt-6 text-center">
                <CheckCircle className="w-12 h-12 text-muted-foreground mx-auto mb-4" />
                <h3 className="text-lg font-semibold mb-2">No attended events</h3>
                <p className="text-muted-foreground">
                  Events you&apos;ve attended will appear here.
                </p>
              </CardContent>
            </Card>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
}
