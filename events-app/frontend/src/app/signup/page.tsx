'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Loader2, Mail, User, Lock, CheckCircle2, AlertCircle, Eye, EyeOff } from 'lucide-react';
import Link from 'next/link';
import { useProfile } from '@/contexts/profile-context';
import { createUserAccount, validateUserPassword } from '@/lib/firebase-auth-email';
import { PasswordRequirements } from '@/components/password-requirements';

export default function SignupPage() {
  const router = useRouter();
  const { initializeProfile } = useProfile();
  const [formData, setFormData] = useState({
    username: '',
    email: '',
    password: '',
  });
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [isLoading, setIsLoading] = useState(false);
  const [success, setSuccess] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showPassword, setShowPassword] = useState(false);
  const [isEmailAlreadyInUse, setIsEmailAlreadyInUse] = useState(false);

  const validateForm = () => {
    const newErrors: Record<string, string> = {};

    // Username validation
    if (!formData.username.trim()) {
      newErrors.username = 'Username is required';
    } else if (formData.username.length < 3) {
      newErrors.username = 'Username must be at least 3 characters';
    } else if (formData.username.length > 50) {
      newErrors.username = 'Username must be less than 50 characters';
    } else if (!/^[a-zA-Z0-9_-]+$/.test(formData.username)) {
      newErrors.username = 'Username can only contain letters, numbers, underscores, and hyphens';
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
    } else {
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

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(false);
    setIsEmailAlreadyInUse(false);

    if (!validateForm()) {
      return;
    }

    setIsLoading(true);

    try {
      // Optional: Validate password against Firebase policy
      try {
        const passwordStatus = await validateUserPassword(formData.password);
        if (!passwordStatus.isValid) {
          const requirements = [];
          if (passwordStatus.containsLowercaseLetter === false) {
            requirements.push('lowercase letter');
          }
          if (passwordStatus.containsUppercaseLetter === false) {
            requirements.push('uppercase letter');
          }
          if (passwordStatus.containsNumericCharacter === false) {
            requirements.push('number');
          }
          if (passwordStatus.containsNonAlphanumericCharacter === false) {
            requirements.push('special character');
          }
          if (requirements.length > 0) {
            setError(`Password must contain: ${requirements.join(', ')}`);
            setIsLoading(false);
            return;
          }
        }
      } catch (validationErr) {
        // Password validation failed, but continue anyway
        console.warn('Password validation error:', validationErr);
      }

      // Create user account with Firebase
      // This follows Firebase's official pattern: createUserWithEmailAndPassword
      const { user, profileId } = await createUserAccount(
        formData.email.trim(),
        formData.password,
        formData.username.trim()
      );

      // User is automatically signed in after account creation
      // Store profile ID in localStorage
      localStorage.setItem('profile_id', profileId);
      
      // Mark that user has logged in before
      localStorage.setItem('baltimore_buzz_has_logged_in', 'true');

      setSuccess(true);
      
      // Reinitialize profile context to load the new profile
      await initializeProfile();
      
      // Redirect to home page after a short delay
      setTimeout(() => {
        router.push('/');
        router.refresh();
      }, 1500);
    } catch (err: any) {
      console.error('Account creation error:', err);
      
      let errorMessage = 'Failed to create account. Please try again.';
      
      // Handle Firebase authentication errors
      if (err.code === 'auth/email-already-in-use') {
        errorMessage = 'This email is already registered.';
        setIsEmailAlreadyInUse(true);
      } else if (err.code === 'auth/invalid-email') {
        setIsEmailAlreadyInUse(false);
        errorMessage = 'Please enter a valid email address.';
      } else if (err.code === 'auth/weak-password') {
        errorMessage = 'Password is too weak. Please use a stronger password (at least 6 characters).';
      } else if (err.code === 'auth/operation-not-allowed') {
        errorMessage = 'Email/password authentication is not enabled. Please contact support.';
      } else if (err.code === 'auth/too-many-requests') {
        errorMessage = 'Too many failed attempts. Please try again later.';
      } else if (err.message) {
        setIsEmailAlreadyInUse(false);
        // Check if it's a backend error
        if (err.message.includes('Not Found') || err.message.includes('404')) {
          errorMessage = 'Backend service unavailable. Please check if the server is running.';
        } else if (err.message.includes('Failed to authenticate') || err.message.includes('401')) {
          errorMessage = 'Authentication failed. Please try again.';
        } else if (err.message.includes('timeout') || err.message.includes('timed out')) {
          errorMessage = 'Request timed out. The server may be slow. Please try again.';
        } else {
          errorMessage = err.message;
        }
      } else {
        setIsEmailAlreadyInUse(false);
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
            <CardTitle className="text-3xl font-bold bg-gradient-to-r from-amber-600 to-orange-600 bg-clip-text text-transparent">Create Your Account</CardTitle>
            <CardDescription className="text-base mt-2">
              Join Baltimore Buzz to discover amazing events tailored to your interests
            </CardDescription>
          </CardHeader>
          <CardContent className="pt-0">
            {success ? (
              <div className="space-y-4 text-center py-8 animate-in fade-in slide-in-from-bottom-4">
                <div className="flex justify-center">
                  <div className="relative">
                    <CheckCircle2 className="h-20 w-20 text-green-500 animate-in zoom-in duration-500" />
                    <div className="absolute inset-0 h-20 w-20 text-green-500 opacity-20 blur-xl animate-pulse"></div>
                  </div>
                </div>
                <h3 className="text-2xl font-bold bg-gradient-to-r from-green-600 to-emerald-600 bg-clip-text text-transparent">Account Created Successfully!</h3>
                <p className="text-gray-600 font-medium">
                  Redirecting you to the home page...
                </p>
              </div>
            ) : (
              <>
                {/* Email/Password Form First */}
                <form onSubmit={handleSubmit} className="space-y-5 mb-6">
                  {error && (
                    <Alert variant="destructive" className="border-red-200 bg-red-50 animate-in slide-in-from-top-2">
                      <AlertCircle className="h-4 w-4" />
                      <AlertDescription className="font-medium">
                        {error}
                        {isEmailAlreadyInUse && (
                          <div className="mt-2">
                            <Link href="/login" className="text-sm underline font-medium text-red-700 hover:text-red-800">
                              Sign in instead
                            </Link>
                          </div>
                        )}
                      </AlertDescription>
                    </Alert>
                  )}

                  <div className="space-y-2">
                    <Label htmlFor="username" className="text-sm font-semibold text-gray-700">Username</Label>
                    <div className="relative group">
                      <User className="absolute left-3 top-1/2 transform -translate-y-1/2 text-amber-500 h-5 w-5 transition-colors group-focus-within:text-amber-600" />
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
                    {/* Show password requirements when user is typing */}
                    {formData.password.length > 0 && (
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
                        Creating Account...
                      </>
                    ) : (
                      'Create Account'
                    )}
                  </Button>

                  <div className="text-center text-sm text-gray-600 pt-2">
                    Already have an account?{' '}
                    <Link href="/login" className="text-amber-600 hover:text-amber-700 font-semibold underline-offset-4 hover:underline transition-colors">
                      Sign in
                    </Link>
                  </div>
                </form>
              </>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

