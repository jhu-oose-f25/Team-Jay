import { 
  signInWithPopup, 
  signInWithCredential,
  GoogleAuthProvider,
  FacebookAuthProvider,
  OAuthProvider,
  User,
  AuthCredential
} from 'firebase/auth';
import { auth, googleProvider, facebookProvider, appleProvider, isFirebaseEnabled } from './firebase';
import { authenticateOAuth } from './api';
import { useRouter } from 'next/navigation';

/**
 * Check if Firebase is enabled and throw if not
 */
function ensureFirebaseEnabled() {
  if (!isFirebaseEnabled || !auth || !googleProvider || !facebookProvider || !appleProvider) {
    throw new Error(
      'Firebase is not configured. Please set NEXT_PUBLIC_FIREBASE_API_KEY, ' +
      'NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN, and NEXT_PUBLIC_FIREBASE_PROJECT_ID environment variables.'
    );
  }
}

/**
 * Sign in with Google using Firebase
 */
export async function signInWithGoogleFirebase(): Promise<User> {
  ensureFirebaseEnabled();
  try {
    const result = await signInWithPopup(auth!, googleProvider!);
    return result.user;
  } catch (error: any) {
    console.error('Firebase Google sign-in error:', error);
    throw error;
  }
}

/**
 * Sign in with Facebook using Firebase
 */
export async function signInWithFacebookFirebase(): Promise<User> {
  ensureFirebaseEnabled();
  try {
    const result = await signInWithPopup(auth!, facebookProvider!);
    return result.user;
  } catch (error: any) {
    console.error('Firebase Facebook sign-in error:', error);
    throw error;
  }
}

/**
 * Sign in with Apple using Firebase
 */
export async function signInWithAppleFirebase(): Promise<User> {
  ensureFirebaseEnabled();
  try {
    const result = await signInWithPopup(auth!, appleProvider!);
    return result.user;
  } catch (error: any) {
    console.error('Firebase Apple sign-in error:', error);
    throw error;
  }
}

/**
 * Get ID token from Firebase user and authenticate with backend
 */
export async function authenticateWithBackend(user: User, provider: 'google' | 'facebook' | 'apple') {
  try {
    // Get Firebase ID token
    const idToken = await user.getIdToken();
    
    // Send to backend for verification and profile creation
    const authResponse = await authenticateOAuth(provider, idToken);
    
    return authResponse;
  } catch (error: any) {
    console.error('Backend authentication error:', error);
    throw error;
  }
}

/**
 * Complete Firebase authentication flow
 * 1. Sign in with Firebase
 * 2. Get ID token
 * 3. Authenticate with backend
 * 4. Return backend auth response
 */
export async function completeFirebaseAuth(
  provider: 'google' | 'facebook' | 'apple'
) {
  let user: User;
  
  // Step 1: Sign in with Firebase
  switch (provider) {
    case 'google':
      user = await signInWithGoogleFirebase();
      break;
    case 'facebook':
      user = await signInWithFacebookFirebase();
      break;
    case 'apple':
      user = await signInWithAppleFirebase();
      break;
    default:
      throw new Error(`Unsupported provider: ${provider}`);
  }
  
  // Step 2 & 3: Authenticate with backend
  const authResponse = await authenticateWithBackend(user, provider);
  
  return {
    firebaseUser: user,
    backendResponse: authResponse,
  };
}

