import { useAuth } from "@clerk/nextjs";
import { authenticateOAuth } from "./api";

/**
 * Authenticate with backend using Clerk token
 * This function should be called from a component that has access to useAuth hook
 */
export async function authenticateWithBackend(
  token: string,
  username?: string
): Promise<{ profileId: string }> {
  if (!token) {
    throw new Error("No authentication token available");
  }

  // Authenticate with backend
  const authResponse = await authenticateOAuth("clerk", token, username);

  return {
    profileId: authResponse.profile_id,
  };
}

