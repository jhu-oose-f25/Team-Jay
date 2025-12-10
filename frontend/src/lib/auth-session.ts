/**
 * Authentication Session Management
 * Handles automatic logout after period of inactivity
 */

const LAST_ACTIVITY_KEY = 'last_activity_timestamp';
const SESSION_DURATION_DAYS = 3;
const SESSION_DURATION_MS = SESSION_DURATION_DAYS * 24 * 60 * 60 * 1000; // 3 days in milliseconds

/**
 * Update the last activity timestamp
 * Call this whenever the user performs an action
 */
export function updateLastActivity(): void {
  if (typeof window === 'undefined') return;
  const timestamp = Date.now();
  localStorage.setItem(LAST_ACTIVITY_KEY, timestamp.toString());
}

/**
 * Get the last activity timestamp
 */
export function getLastActivity(): number | null {
  if (typeof window === 'undefined') return null;
  const timestamp = localStorage.getItem(LAST_ACTIVITY_KEY);
  return timestamp ? parseInt(timestamp, 10) : null;
}

/**
 * Check if the session has expired (3 days of inactivity)
 */
export function isSessionExpired(): boolean {
  if (typeof window === 'undefined') return false;
  
  const lastActivity = getLastActivity();
  if (!lastActivity) {
    // No last activity recorded, consider session expired
    return true;
  }
  
  const now = Date.now();
  const timeSinceLastActivity = now - lastActivity;
  
  return timeSinceLastActivity >= SESSION_DURATION_MS;
}

/**
 * Clear the last activity timestamp (call on logout)
 */
export function clearLastActivity(): void {
  if (typeof window === 'undefined') return;
  localStorage.removeItem(LAST_ACTIVITY_KEY);
}

/**
 * Get the number of days until session expires
 * Returns null if session is expired or no activity recorded
 */
export function getDaysUntilExpiry(): number | null {
  if (typeof window === 'undefined') return null;
  
  const lastActivity = getLastActivity();
  if (!lastActivity) return null;
  
  const now = Date.now();
  const timeSinceLastActivity = now - lastActivity;
  
  if (timeSinceLastActivity >= SESSION_DURATION_MS) {
    return 0; // Already expired
  }
  
  const timeUntilExpiry = SESSION_DURATION_MS - timeSinceLastActivity;
  const daysUntilExpiry = timeUntilExpiry / (24 * 60 * 60 * 1000);
  
  return Math.ceil(daysUntilExpiry);
}

/**
 * Initialize session tracking
 * Call this when user logs in
 */
export function initializeSession(): void {
  updateLastActivity();
}

