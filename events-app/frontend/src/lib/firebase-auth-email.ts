import { 
  getAuth, 
  createUserWithEmailAndPassword, 
  signInWithEmailAndPassword,
  signOut,
  User,
  validatePassword
} from 'firebase/auth';
import { auth, isFirebaseEnabled } from './firebase';
import { authenticateOAuth } from './api';

/**
 * Check if Firebase is enabled and throw if not
 */
function ensureFirebaseEnabled() {
  if (!isFirebaseEnabled || !auth) {
    throw new Error(
      'Firebase is not configured. Please set NEXT_PUBLIC_FIREBASE_API_KEY, ' +
      'NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN, and NEXT_PUBLIC_FIREBASE_PROJECT_ID environment variables.'
    );
  }
}

/**
 * Create a new user account with email and password
 * Follows Firebase's official pattern for password-based authentication
 */
export async function createUserAccount(
  email: string,
  password: string,
  username?: string
): Promise<{ user: User; profileId: string }> {
  ensureFirebaseEnabled();
  try {
    // Create Firebase user account
    const userCredential = await createUserWithEmailAndPassword(auth!, email, password);
    const user = userCredential.user;

    // Get Firebase ID token
    const idToken = await user.getIdToken();

    // Authenticate with backend to create/update profile
    const authResponse = await authenticateOAuth('firebase', idToken, username);

    return {
      user,
      profileId: authResponse.profile_id,
    };
  } catch (error: any) {
    console.error('Error creating user account:', error);
    throw error;
  }
}

/**
 * Sign in a user with email and password
 * Follows Firebase's official pattern for password-based authentication
 */
export async function signInUser(
  email: string,
  password: string
): Promise<{ user: User; profileId: string }> {
  ensureFirebaseEnabled();
  try {
    // Sign in with Firebase
    const userCredential = await signInWithEmailAndPassword(auth!, email, password);
    const user = userCredential.user;

    // Get Firebase ID token
    const idToken = await user.getIdToken();

    // Authenticate with backend to get/create profile
    const authResponse = await authenticateOAuth('firebase', idToken);

    return {
      user,
      profileId: authResponse.profile_id,
    };
  } catch (error: any) {
    console.error('Error signing in user:', error);
    throw error;
  }
}

/**
 * Sign out the current user
 */
export async function signOutUser(): Promise<void> {
  ensureFirebaseEnabled();
  try {
    await signOut(auth!);
  } catch (error: any) {
    console.error('Error signing out:', error);
    throw error;
  }
}

/**
 * Validate password against Firebase password policy
 */
export async function validateUserPassword(password: string): Promise<{
  isValid: boolean;
  containsLowercaseLetter?: boolean;
  containsUppercaseLetter?: boolean;
  containsNumericCharacter?: boolean;
  containsNonAlphanumericCharacter?: boolean;
  minLength?: number;
  maxLength?: number;
}> {
  ensureFirebaseEnabled();
  try {
    const status = await validatePassword(auth!, password);
    return status;
  } catch (error: any) {
    console.error('Error validating password:', error);
    throw error;
  }
}

/**
 * Get the current authenticated user
 */
export function getCurrentUser(): User | null {
  if (!isFirebaseEnabled || !auth) {
    return null;
  }
  return auth.currentUser;
}

