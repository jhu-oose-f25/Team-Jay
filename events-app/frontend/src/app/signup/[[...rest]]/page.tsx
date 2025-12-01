'use client';

import { SignUp } from "@clerk/nextjs";
import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { useUser, useAuth } from "@clerk/nextjs";
import { authenticateWithBackend } from "@/lib/clerk-auth";
import { useProfile } from "@/contexts/profile-context";

export default function SignupPage() {
  const router = useRouter();
  const { user, isLoaded } = useUser();
  const { getToken } = useAuth();
  const { initializeProfile } = useProfile();

  useEffect(() => {
    const handleAuth = async () => {
      if (isLoaded && user) {
        try {
          // Get Clerk token
          const token = await getToken();
          if (!token) {
            console.error('No token available');
            return;
          }

          // Get username from Clerk user metadata or primary email
          const username = user.username || user.primaryEmailAddress?.emailAddress?.split('@')[0];
          
          // Authenticate with backend
          const result = await authenticateWithBackend(token, username);

          // Store profile ID
          localStorage.setItem('profile_id', result.profileId);
          localStorage.setItem('baltimore_buzz_has_logged_in', 'true');

          // Reinitialize profile context
          await initializeProfile();

          // Redirect to home
          router.push('/');
          router.refresh();
        } catch (err) {
          console.error('Authentication error:', err);
        }
      }
    };

    handleAuth();
  }, [user, isLoaded, router, initializeProfile, getToken]);

  return (
    <div className="min-h-screen flex items-center justify-center relative px-4 py-12 overflow-hidden">
      {/* Animated background gradient */}
      <div className="absolute inset-0 bg-gradient-to-br from-amber-50 via-yellow-50 to-orange-50 animate-gradient"></div>
      
      {/* Decorative shapes */}
      <div className="absolute top-20 left-10 w-72 h-72 bg-amber-200/30 rounded-full mix-blend-multiply filter blur-xl opacity-70 animate-blob"></div>
      <div className="absolute top-40 right-10 w-72 h-72 bg-yellow-200/30 rounded-full mix-blend-multiply filter blur-xl opacity-70 animate-blob animation-delay-2000"></div>
      <div className="absolute -bottom-8 left-1/2 w-72 h-72 bg-orange-200/30 rounded-full mix-blend-multiply filter blur-xl opacity-70 animate-blob animation-delay-4000"></div>
      
      {/* Floating Bee Icon */}
      <div className="absolute top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2 pointer-events-none z-0">
        <div className="relative">
          <div className="text-9xl animate-bounce-slow opacity-20">🐝</div>
          <div className="absolute inset-0 text-9xl opacity-10 blur-2xl animate-pulse">🐝</div>
        </div>
      </div>
      
      <div className="relative z-10">
        <SignUp 
          appearance={{
            elements: {
              rootBox: "mx-auto",
              card: "shadow-2xl border-0 backdrop-blur-xl bg-white/90",
            },
          }}
          routing="path"
          path="/signup"
          signInUrl="/login"
        />
      </div>
    </div>
  );
}

