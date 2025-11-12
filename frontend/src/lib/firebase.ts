import { initializeApp, getApps, FirebaseApp } from 'firebase/app';
import { getAuth, Auth, GoogleAuthProvider, FacebookAuthProvider, OAuthProvider } from 'firebase/auth';

// Firebase configuration
// Values from Firebase Console → Project Settings → General → Your apps
const firebaseConfig = {
  apiKey: process.env.NEXT_PUBLIC_FIREBASE_API_KEY,
  authDomain: process.env.NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN,
  projectId: process.env.NEXT_PUBLIC_FIREBASE_PROJECT_ID,
  storageBucket: process.env.NEXT_PUBLIC_FIREBASE_STORAGE_BUCKET,
  messagingSenderId: process.env.NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID,
  appId: process.env.NEXT_PUBLIC_FIREBASE_APP_ID,
  measurementId: process.env.NEXT_PUBLIC_FIREBASE_MEASUREMENT_ID, // Optional: for Analytics
};

// Check if Firebase is configured
const isFirebaseConfigured = !!(
  firebaseConfig.apiKey &&
  firebaseConfig.authDomain &&
  firebaseConfig.projectId
);

// Initialize Firebase (only if configured and not already initialized)
let app: FirebaseApp | null = null;
if (isFirebaseConfigured) {
  try {
    if (getApps().length === 0) {
      app = initializeApp(firebaseConfig);
    } else {
      app = getApps()[0];
    }
  } catch (error) {
    console.error('Failed to initialize Firebase:', error);
    app = null;
  }
} else {
  if (typeof window !== 'undefined') {
    console.warn(
      'Firebase is not configured. Please set NEXT_PUBLIC_FIREBASE_API_KEY, ' +
      'NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN, and NEXT_PUBLIC_FIREBASE_PROJECT_ID environment variables. ' +
      'Social login features will be disabled.'
    );
  }
}

// Initialize Firebase Auth (only if Firebase is configured)
export const auth: Auth | null = app ? getAuth(app) : null;

// Auth providers (only if Firebase is configured)
export const googleProvider: GoogleAuthProvider | null = app ? new GoogleAuthProvider() : null;
export const facebookProvider: FacebookAuthProvider | null = app ? new FacebookAuthProvider() : null;
export const appleProvider: OAuthProvider | null = app ? new OAuthProvider('apple.com') : null;

// Configure providers (only if they exist)
if (googleProvider) {
  googleProvider.addScope('email');
  googleProvider.addScope('profile');
}
if (facebookProvider) {
  facebookProvider.addScope('email');
  facebookProvider.addScope('public_profile');
}
if (appleProvider) {
  appleProvider.addScope('email');
  appleProvider.addScope('name');
}

// Export Firebase configuration status
export const isFirebaseEnabled = isFirebaseConfigured && app !== null;

export default app;

