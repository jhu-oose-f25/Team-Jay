'use client';

import { useState } from 'react';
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
import { initializeSession } from '@/lib/auth-session';
import { User as UserIcon } from 'lucide-react';
import { PasswordRequirements } from '@/components/password-requirements';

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

      // Initialize session tracking (3 days from now)
      initializeSession();

      // Reinitialize profile context and wait for it to complete
      await initializeProfile();

      // Wait a moment to ensure profile context state has updated
      // This prevents race condition where home page redirects back to login
      await new Promise(resolve => setTimeout(resolve, 300));

      // Redirect to home using replace to avoid adding to history
      router.replace('/');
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
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 via-white to-purple-50 px-4 py-12">
      <Card className="w-full max-w-md shadow-lg">
        <CardHeader className="space-y-1 text-center">
          <div className="flex justify-center mb-4">
            <div className="text-4xl">🐝</div>
          </div>
          <CardTitle className="text-2xl font-bold">
            {isSignUp ? 'Create Your Account' : 'Welcome Back'}
          </CardTitle>
          <CardDescription>
            {isSignUp
              ? 'Join Baltimore Buzz to discover amazing events tailored to your interests'
              : 'Sign in to your account to continue'}
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleEmailPasswordAuth} className="space-y-4">
            {error && (
              <Alert variant="destructive">
                <AlertCircle className="h-4 w-4" />
                <AlertDescription>{error}</AlertDescription>
              </Alert>
            )}

            {isSignUp && (
              <div className="space-y-2">
                <Label htmlFor="username">Username</Label>
                <div className="relative">
                  <UserIcon className="absolute left-3 top-1/2 transform -translate-y-1/2 text-muted-foreground h-4 w-4" />
                  <Input
                    id="username"
                    type="text"
                    placeholder="johndoe"
                    value={formData.username}
                    onChange={(e) => handleChange('username', e.target.value)}
                    className={`pl-10 ${errors.username ? 'border-red-500' : ''}`}
                    disabled={isLoading}
                  />
                </div>
                {errors.username && (
                  <p className="text-sm text-red-500">{errors.username}</p>
                )}
              </div>
            )}

            <div className="space-y-2">
              <Label htmlFor="email">Email</Label>
              <div className="relative">
                <Mail className="absolute left-3 top-1/2 transform -translate-y-1/2 text-muted-foreground h-4 w-4" />
                <Input
                  id="email"
                  type="email"
                  placeholder="john@example.com"
                  value={formData.email}
                  onChange={(e) => handleChange('email', e.target.value)}
                  className={`pl-10 ${errors.email ? 'border-red-500' : ''}`}
                  disabled={isLoading}
                />
              </div>
              {errors.email && (
                <p className="text-sm text-red-500">{errors.email}</p>
              )}
            </div>

            <div className="space-y-2">
              <Label htmlFor="password">Password</Label>
              <div className="relative">
                <Lock className="absolute left-3 top-1/2 transform -translate-y-1/2 text-muted-foreground h-4 w-4" />
                <Input
                  id="password"
                  type={showPassword ? 'text' : 'password'}
                  placeholder="••••••••"
                  value={formData.password}
                  onChange={(e) => handleChange('password', e.target.value)}
                  className={`pl-10 pr-10 ${errors.password ? 'border-red-500' : ''}`}
                  disabled={isLoading}
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3 top-1/2 transform -translate-y-1/2 text-muted-foreground hover:text-foreground focus:outline-none"
                  tabIndex={-1}
                >
                  {showPassword ? (
                    <EyeOff className="h-4 w-4" />
                  ) : (
                    <Eye className="h-4 w-4" />
                  )}
                </button>
              </div>
              {errors.password && (
                <p className="text-sm text-red-500">{errors.password}</p>
              )}
              {/* Show password requirements only when signing up */}
              {isSignUp && formData.password.length > 0 && (
                <PasswordRequirements password={formData.password} />
              )}
            </div>

            <Button
              type="submit"
              className="w-full"
              disabled={isLoading}
            >
              {isLoading ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  {isSignUp ? 'Creating Account...' : 'Signing In...'}
                </>
              ) : (
                isSignUp ? 'Create Account' : 'Sign In'
              )}
            </Button>

            <div className="text-center text-sm text-muted-foreground">
              {isSignUp ? (
                <>
                  Already have an account?{' '}
                  <button
                    type="button"
                    onClick={() => setIsSignUp(false)}
                    className="text-[var(--brand)] hover:underline"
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
                    className="text-[var(--brand)] hover:underline"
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

