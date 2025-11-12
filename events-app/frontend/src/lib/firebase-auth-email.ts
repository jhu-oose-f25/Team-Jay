import { 
  getAuth, 
  createUserWithEmailAndPassword, 
  signInWithEmailAndPassword,
  signOut,
  User,
  validatePassword
} from 'firebase/auth';
import { auth } from './firebase';
import { authenticateOAuth } from './api';

/**
 * Create a new user account with email and password
 * Follows Firebase's official pattern for password-based authentication
 */
export async function createUserAccount(
  email: string,
  password: string,
  username?: string
): Promise<{ user: User; profileId: string }> {
  try {
    // Create Firebase user account
    const userCredential = await createUserWithEmailAndPassword(auth, email, password);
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
  try {
    // Sign in with Firebase
    const userCredential = await signInWithEmailAndPassword(auth, email, password);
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
  try {
    await signOut(auth);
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
  try {
    const status = await validatePassword(auth, password);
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
  return auth.currentUser;
}

