# Clerk Authentication Migration

This document describes the migration from Firebase Authentication to Clerk Authentication.

## ✅ What Was Done

### Frontend Changes

1. **Installed Clerk Package**
   - Added `@clerk/nextjs` package to `package.json`

2. **Created Middleware**
   - Added `src/middleware.ts` with `clerkMiddleware()` from `@clerk/nextjs/server`

3. **Updated Root Layout**
   - Wrapped the app with `<ClerkProvider>` in `src/app/layout.tsx`

4. **Created Clerk Auth Helper**
   - Added `src/lib/clerk-auth.ts` with helper functions for Clerk authentication

5. **Updated Login Page**
   - Replaced custom Firebase login form with Clerk's `<SignIn>` component
   - Added automatic backend authentication after Clerk sign-in

6. **Updated Signup Page**
   - Replaced custom Firebase signup form with Clerk's `<SignUp>` component
   - Added automatic backend authentication after Clerk sign-up

7. **Updated Site Header**
   - Replaced Firebase sign-out with Clerk's `signOut()` function
   - Updated user detection to use Clerk's `useUser()` hook

8. **Updated Profile Context**
   - Integrated Clerk authentication state
   - Automatically authenticates with backend when Clerk user is detected

9. **Updated API Client**
   - Added support for "clerk" provider in `authenticateOAuth()` function

### Backend Changes

1. **Added Clerk Token Verification**
   - Created `verify_clerk_token()` function in `api.py`
   - Decodes Clerk JWT tokens and fetches user details from Clerk API

2. **Added Clerk Authentication Endpoint**
   - Created `/auth/clerk` endpoint
   - Handles user profile creation/linking similar to Firebase endpoint

## 🔧 Setup Instructions

### 1. Get Clerk API Keys

1. Go to [Clerk Dashboard](https://dashboard.clerk.com/)
2. Create a new application or select your existing application
3. Go to **API Keys** page
4. Copy your **Publishable Key** and **Secret Key**

### 2. Configure Environment Variables

#### Frontend (`.env.local`)

Add these to `events-app/frontend/.env.local`:

```bash
# Clerk Configuration
NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY=YOUR_PUBLISHABLE_KEY
CLERK_SECRET_KEY=YOUR_SECRET_KEY
```

**Important:** The `CLERK_SECRET_KEY` is used by the backend, but you can also add it to the frontend `.env.local` if needed. However, Clerk recommends using environment variables securely.

#### Backend (`.env`)

Add this to `events-app/backend/.env`:

```bash
# Clerk Configuration
CLERK_SECRET_KEY=YOUR_SECRET_KEY
```

### 3. Configure Clerk Application

1. In Clerk Dashboard, go to **Paths**
2. Set:
   - **Sign-in path**: `/login`
   - **Sign-up path**: `/signup`
   - **After sign-in URL**: `/`
   - **After sign-up URL**: `/`

3. (Optional) Configure social providers:
   - Go to **User & Authentication** → **Social Connections**
   - Enable Google, Facebook, Apple, etc. as needed

### 4. Verify `.gitignore`

Make sure `.env.local` and `.env` are in your `.gitignore` file to prevent committing secrets.

## 🎯 How It Works

### Authentication Flow

1. User visits `/login` or `/signup`
2. Clerk's `<SignIn>` or `<SignUp>` component handles authentication
3. After successful authentication, Clerk provides a JWT token
4. Frontend calls backend `/auth/clerk` endpoint with the token
5. Backend verifies token with Clerk API and creates/links user profile
6. User is redirected to home page with profile loaded

### Token Verification

The backend verifies Clerk tokens by:
1. Decoding the JWT to extract user ID
2. Fetching user details from Clerk API using the secret key
3. Creating or linking user profile in the database

## 📋 Migration Notes

### Removed Firebase Dependencies

The following Firebase-related code is no longer used but hasn't been removed yet:
- `src/lib/firebase.ts`
- `src/lib/firebase-auth-email.ts`
- Firebase environment variables (can be removed from `.env.local`)

You can safely remove these files after confirming Clerk authentication works.

### Backward Compatibility

The migration maintains backward compatibility:
- Existing profiles in the database will still work
- The backend still supports Firebase authentication (if needed)
- Profile context falls back to localStorage if Clerk user is not available

## 🚀 Testing

1. **Start the development servers:**
   ```bash
   cd events-app
   ./start-fullstack.sh
   ```

2. **Test Sign Up:**
   - Navigate to `http://localhost:3000/signup`
   - Create a new account using Clerk
   - Verify you're redirected to home page
   - Check that your profile is created in the database

3. **Test Sign In:**
   - Sign out
   - Navigate to `http://localhost:3000/login`
   - Sign in with your account
   - Verify you're redirected and profile loads correctly

4. **Test Sign Out:**
   - Click on your avatar in the header
   - Click "Log Out"
   - Verify you're signed out and redirected to login

## ⚠️ Important Notes

1. **Environment Variables**: Make sure to set `CLERK_SECRET_KEY` in your backend `.env` file. Without it, Clerk authentication will fail.

2. **Clerk Dashboard**: You need to configure your Clerk application paths to match your routes (`/login`, `/signup`).

3. **Token Security**: Clerk tokens are JWTs that are verified server-side. The backend uses the secret key to verify tokens with Clerk's API.

4. **User Migration**: Existing Firebase users will need to sign up again with Clerk. Their profiles can be linked by email if needed.

## 🔍 Troubleshooting

### "Clerk secret key not configured"
- Make sure `CLERK_SECRET_KEY` is set in `events-app/backend/.env`
- Restart the backend server after adding the environment variable

### "No authentication token available"
- Make sure Clerk is properly initialized in the frontend
- Check that `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY` is set in `.env.local`
- Restart the frontend dev server after adding the environment variable

### Authentication works but profile doesn't load
- Check backend logs for errors in `/auth/clerk` endpoint
- Verify that the backend can reach Clerk's API (check network/firewall)
- Check that the Clerk secret key has the correct permissions

## 📚 Resources

- [Clerk Next.js Documentation](https://clerk.com/docs/quickstarts/nextjs)
- [Clerk API Reference](https://clerk.com/docs/reference/backend-api)
- [Clerk Dashboard](https://dashboard.clerk.com/)

