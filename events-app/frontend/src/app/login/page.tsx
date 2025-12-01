'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Loader2, Mail, Lock, AlertCircle, Eye, EyeOff } from 'lucide-react';
import Link from 'next/link';
import { useProfile } from '@/contexts/profile-context';
import { createUserAccount, signInUser } from '@/lib/firebase-auth-email';
import { User as UserIcon } from 'lucide-react';
import { PasswordRequirements } from '@/components/password-requirements';

const HAS_LOGGED_IN_KEY = 'baltimore_buzz_has_logged_in';

export default function LoginPage() {
  const router = useRouter();
  const { initializeProfile } = useProfile();
  const [formData, setFormData] = useState({
    username: '',
    email: '',
    password: '',
  });
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isSignUp, setIsSignUp] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [hasLoggedInBefore, setHasLoggedInBefore] = useState(false);

  // Check if user has logged in before
  useEffect(() => {
    const hasLoggedIn = localStorage.getItem(HAS_LOGGED_IN_KEY) === 'true';
    setHasLoggedInBefore(hasLoggedIn);
  }, []);

  const validateForm = () => {
    const newErrors: Record<string, string> = {};

    // Username validation (only for signup)
    if (isSignUp) {
      if (!formData.username.trim()) {
        newErrors.username = 'Username is required';
      } else if (formData.username.length < 3) {
        newErrors.username = 'Username must be at least 3 characters';
      } else if (formData.username.length > 50) {
        newErrors.username = 'Username must be less than 50 characters';
      } else if (!/^[a-zA-Z0-9_-]+$/.test(formData.username)) {
        newErrors.username = 'Username can only contain letters, numbers, underscores, and hyphens';
      }
    }

    // Email validation
    if (!formData.email.trim()) {
      newErrors.email = 'Email is required';
    } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(formData.email)) {
      newErrors.email = 'Please enter a valid email address';
    }

    // Password validation
    if (!formData.password.trim()) {
      newErrors.password = 'Password is required';
    } else if (isSignUp) {
      // Apply password requirements only for signup
      const password = formData.password;
      const requirements: string[] = [];
      
      if (password.length < 6) {
        requirements.push('at least 6 characters');
      }
      if (!/[a-z]/.test(password)) {
        requirements.push('a lowercase letter');
      }
      if (!/[A-Z]/.test(password)) {
        requirements.push('an uppercase letter');
      }
      if (!/[0-9]/.test(password)) {
        requirements.push('a number');
      }
      
      if (requirements.length > 0) {
        newErrors.password = `Password must contain ${requirements.join(', ')}`;
      }
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const validatePasswordRequirements = (password: string): string[] => {
    const requirements: string[] = [];
    if (password.length < 6) {
      requirements.push('at least 6 characters');
    }
    if (!/[a-z]/.test(password)) {
      requirements.push('a lowercase letter');
    }
    if (!/[A-Z]/.test(password)) {
      requirements.push('an uppercase letter');
    }
    if (!/[0-9]/.test(password)) {
      requirements.push('a number');
    }
    return requirements;
  };

  const handleEmailPasswordAuth = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setErrors({});

    if (!validateForm()) {
      return;
    }

    // For sign-in, don't validate password requirements - just attempt authentication
    // This prevents giving attackers information about password format

    setIsLoading(true);

    try {
      let result;
      
      if (isSignUp) {
        // Create new user account
        // This follows Firebase's official pattern: createUserWithEmailAndPassword
        result = await createUserAccount(
          formData.email.trim(),
          formData.password,
          formData.username.trim()
        );
      } else {
        // Sign in existing user
        // This follows Firebase's official pattern: signInWithEmailAndPassword
        result = await signInUser(
          formData.email.trim(),
          formData.password
        );
      }

      // User is signed in automatically after successful authentication
      // Store profile ID
      localStorage.setItem('profile_id', result.profileId);

      // Mark that user has logged in before
      localStorage.setItem(HAS_LOGGED_IN_KEY, 'true');

      // Reinitialize profile context
      await initializeProfile();

      // Redirect to home
      router.push('/');
      router.refresh();
    } catch (err: any) {
      console.error('Authentication error:', err);
      
      let errorMessage = `Failed to ${isSignUp ? 'sign up' : 'sign in'}. Please try again.`;
      const newErrors: Record<string, string> = {};
      
      // Handle Firebase authentication errors
      if (isSignUp) {
        // For signup, show specific error messages
        if (err.code === 'auth/email-already-in-use') {
          newErrors.email = 'This email is already registered. Please sign in instead.';
          errorMessage = 'This email is already registered. Please sign in instead.';
        } else if (err.code === 'auth/invalid-email') {
          newErrors.email = 'Please enter a valid email address.';
          errorMessage = 'Please enter a valid email address.';
        } else if (err.code === 'auth/weak-password') {
          const passwordRequirements = validatePasswordRequirements(formData.password);
          newErrors.password = `Password must contain ${passwordRequirements.join(', ')}`;
          errorMessage = 'Password does not meet requirements. Please check below.';
        } else if (err.code === 'auth/operation-not-allowed') {
          errorMessage = 'Email/password authentication is not enabled. Please contact support.';
        } else if (err.message) {
          if (err.message.includes('Not Found') || err.message.includes('404')) {
            errorMessage = 'Backend service unavailable. Please check if the server is running on http://localhost:8000';
          } else {
            errorMessage = err.message;
          }
        }
      } else {
        // For login, use generic error message for security (don't reveal which field is wrong)
        if (err.code === 'auth/user-not-found' || 
            err.code === 'auth/wrong-password' || 
            err.code === 'auth/invalid-credential' ||
            err.code === 'auth/invalid-email') {
          errorMessage = 'Email or password is invalid. Please try again.';
        } else if (err.code === 'auth/too-many-requests') {
          errorMessage = 'Too many failed attempts. Please try again later.';
        } else if (err.code === 'auth/operation-not-allowed') {
          errorMessage = 'Email/password authentication is not enabled. Please contact support.';
        } else if (err.message) {
          if (err.message.includes('Not Found') || err.message.includes('404')) {
            errorMessage = 'Backend service unavailable. Please check if the server is running on http://localhost:8000';
          } else {
            errorMessage = err.message;
          }
        }
      }
      
      // Update errors state with field-specific errors
      if (Object.keys(newErrors).length > 0) {
        setErrors(prev => ({ ...prev, ...newErrors }));
      }
      
      setError(errorMessage);
    } finally {
      setIsLoading(false);
    }
  };

  const handleChange = (field: string, value: string) => {
    setFormData(prev => ({ ...prev, [field]: value }));
    // Clear error for this field when user starts typing
    if (errors[field]) {
      setErrors(prev => {
        const newErrors = { ...prev };
        delete newErrors[field];
        return newErrors;
      });
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center relative px-4 py-12 overflow-hidden">
      {/* Animated background gradient */}
      <div className="absolute inset-0 bg-gradient-to-br from-amber-50 via-yellow-50 to-orange-50 animate-gradient"></div>
      
      {/* Decorative shapes */}
      <div className="absolute top-20 left-10 w-72 h-72 bg-amber-200/30 rounded-full mix-blend-multiply filter blur-xl opacity-70 animate-blob"></div>
      <div className="absolute top-40 right-10 w-72 h-72 bg-yellow-200/30 rounded-full mix-blend-multiply filter blur-xl opacity-70 animate-blob animation-delay-2000"></div>
      <div className="absolute -bottom-8 left-1/2 w-72 h-72 bg-orange-200/30 rounded-full mix-blend-multiply filter blur-xl opacity-70 animate-blob animation-delay-4000"></div>
      
      <Card className="w-full max-w-md shadow-2xl border-0 backdrop-blur-xl bg-white/90 relative z-10 transform transition-all duration-300 hover:shadow-3xl">
        <CardHeader className="space-y-1 text-center pb-6">
          <div className="flex justify-center mb-6">
            <div className="relative">
              <div className="text-6xl animate-bounce-slow">🐝</div>
              <div className="absolute inset-0 text-6xl opacity-20 blur-xl">🐝</div>
            </div>
          </div>
          <CardTitle className="text-3xl font-bold bg-gradient-to-r from-amber-600 to-orange-600 bg-clip-text text-transparent">
            {isSignUp 
              ? 'Create Your Account' 
              : hasLoggedInBefore 
                ? 'Welcome Back' 
                : 'Welcome to Baltimore Buzz'}
          </CardTitle>
          <CardDescription className="text-base mt-2">
            {isSignUp
              ? 'Join Baltimore Buzz to discover amazing events tailored to your interests'
              : hasLoggedInBefore
                ? 'Sign in to your account to continue'
                : 'Discover amazing events happening in Baltimore. Sign in to get started.'}
          </CardDescription>
        </CardHeader>
        <CardContent className="pt-0">
          <form onSubmit={handleEmailPasswordAuth} className="space-y-5">
            {error && (
              <Alert variant="destructive" className="border-red-200 bg-red-50 animate-in slide-in-from-top-2">
                <AlertCircle className="h-4 w-4" />
                <AlertDescription className="font-medium">{error}</AlertDescription>
              </Alert>
            )}

            {isSignUp && (
              <div className="space-y-2">
                <Label htmlFor="username" className="text-sm font-semibold text-gray-700">Username</Label>
                <div className="relative group">
                  <UserIcon className="absolute left-3 top-1/2 transform -translate-y-1/2 text-amber-500 h-5 w-5 transition-colors group-focus-within:text-amber-600" />
                  <Input
                    id="username"
                    type="text"
                    placeholder="johndoe"
                    value={formData.username}
                    onChange={(e) => handleChange('username', e.target.value)}
                    className={`pl-11 h-11 border-2 transition-all focus:border-amber-500 focus:ring-2 focus:ring-amber-200 ${errors.username ? 'border-red-500 focus:border-red-500 focus:ring-red-200' : 'border-gray-200'}`}
                    disabled={isLoading}
                  />
                </div>
                {errors.username && (
                  <p className="text-sm text-red-600 font-medium animate-in slide-in-from-top-1">{errors.username}</p>
                )}
              </div>
            )}

            <div className="space-y-2">
              <Label htmlFor="email" className="text-sm font-semibold text-gray-700">Email</Label>
              <div className="relative group">
                <Mail className="absolute left-3 top-1/2 transform -translate-y-1/2 text-amber-500 h-5 w-5 transition-colors group-focus-within:text-amber-600" />
                <Input
                  id="email"
                  type="email"
                  placeholder="john@example.com"
                  value={formData.email}
                  onChange={(e) => handleChange('email', e.target.value)}
                  className={`pl-11 h-11 border-2 transition-all focus:border-amber-500 focus:ring-2 focus:ring-amber-200 ${errors.email ? 'border-red-500 focus:border-red-500 focus:ring-red-200' : 'border-gray-200'}`}
                  disabled={isLoading}
                />
              </div>
              {errors.email && (
                <p className="text-sm text-red-600 font-medium animate-in slide-in-from-top-1">{errors.email}</p>
              )}
            </div>

            <div className="space-y-2">
              <Label htmlFor="password" className="text-sm font-semibold text-gray-700">Password</Label>
              <div className="relative group">
                <Lock className="absolute left-3 top-1/2 transform -translate-y-1/2 text-amber-500 h-5 w-5 transition-colors group-focus-within:text-amber-600" />
                <Input
                  id="password"
                  type={showPassword ? 'text' : 'password'}
                  placeholder="••••••••"
                  value={formData.password}
                  onChange={(e) => handleChange('password', e.target.value)}
                  className={`pl-11 pr-11 h-11 border-2 transition-all focus:border-amber-500 focus:ring-2 focus:ring-amber-200 ${errors.password ? 'border-red-500 focus:border-red-500 focus:ring-red-200' : 'border-gray-200'}`}
                  disabled={isLoading}
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3 top-1/2 transform -translate-y-1/2 text-gray-400 hover:text-amber-600 focus:outline-none transition-colors"
                  tabIndex={-1}
                >
                  {showPassword ? (
                    <EyeOff className="h-5 w-5" />
                  ) : (
                    <Eye className="h-5 w-5" />
                  )}
                </button>
              </div>
              {errors.password && (
                <p className="text-sm text-red-600 font-medium animate-in slide-in-from-top-1">{errors.password}</p>
              )}
              {/* Show password requirements only when signing up */}
              {isSignUp && formData.password.length > 0 && (
                <PasswordRequirements password={formData.password} />
              )}
            </div>

            <Button
              type="submit"
              className="w-full h-12 bg-gradient-to-r from-amber-500 to-orange-500 hover:from-amber-600 hover:to-orange-600 text-white font-semibold text-base shadow-lg hover:shadow-xl transition-all duration-300 transform hover:scale-[1.02] disabled:opacity-50 disabled:cursor-not-allowed disabled:transform-none"
              disabled={isLoading}
            >
              {isLoading ? (
                <>
                  <Loader2 className="mr-2 h-5 w-5 animate-spin" />
                  {isSignUp ? 'Creating Account...' : 'Signing In...'}
                </>
              ) : (
                isSignUp ? 'Create Account' : 'Sign In'
              )}
            </Button>

            <div className="text-center text-sm text-gray-600 pt-2">
              {isSignUp ? (
                <>
                  Already have an account?{' '}
                  <button
                    type="button"
                    onClick={() => setIsSignUp(false)}
                    className="text-amber-600 hover:text-amber-700 font-semibold underline-offset-4 hover:underline transition-colors"
                  >
                    Sign in
                  </button>
                </>
              ) : (
                <>
                  Don't have an account?{' '}
                  <button
                    type="button"
                    onClick={() => setIsSignUp(true)}
                    className="text-amber-600 hover:text-amber-700 font-semibold underline-offset-4 hover:underline transition-colors"
                  >
                    Create account
                  </button>
                </>
              )}
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}

