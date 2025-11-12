# Firebase Authentication Setup Guide

This guide will help you integrate Firebase Authentication with your Baltimore Events app.

## Step 1: Get Firebase Configuration

1. Go to [Firebase Console](https://console.firebase.google.com/)
2. Select your project: **fall25oose-team-jay**
3. Click the gear icon ⚙️ → **Project settings**
4. Scroll down to **Your apps** section
5. If you don't have a web app yet:
   - Click **Add app** → **Web** (</> icon)
   - Register app with nickname: "Baltimore Events Web"
   - Copy the configuration values

6. Copy these values from the Firebase config:

```javascript
const firebaseConfig = {
  apiKey: "AIza...",
  authDomain: "fall25oose-team-jay.firebaseapp.com",
  projectId: "fall25oose-team-jay",
  storageBucket: "fall25oose-team-jay.appspot.com",
  messagingSenderId: "123456789",
  appId: "1:123456789:web:abcdef"
};
```

## Step 2: Enable Authentication Providers

1. In Firebase Console, go to **Authentication** → **Sign-in method**
2. Enable the providers you want:
   - **Google**: Click → Enable → Save
   - **Facebook**: Click → Enable → Add App ID and App Secret → Save
   - **Apple**: Click → Enable → Configure → Save

## Step 3: Configure Environment Variables

### Frontend (`.env.local`)

Add these to `events-app/frontend/.env.local`:

```bash
# Firebase Configuration
NEXT_PUBLIC_FIREBASE_API_KEY=your-api-key-here
NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN=fall25oose-team-jay.firebaseapp.com
NEXT_PUBLIC_FIREBASE_PROJECT_ID=fall25oose-team-jay
NEXT_PUBLIC_FIREBASE_STORAGE_BUCKET=fall25oose-team-jay.appspot.com
NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID=your-messaging-sender-id
NEXT_PUBLIC_FIREBASE_APP_ID=your-app-id-here

# Keep existing OAuth configs (optional - can use Firebase instead)
NEXT_PUBLIC_GOOGLE_CLIENT_ID=521832403308-4pa3tegb1t1599tv85qq63c8rdno2noq.apps.googleusercontent.com
```

### Backend (`.env`)

Add to `events-app/backend/.env`:

```bash
# Firebase Configuration (optional - for token validation)
FIREBASE_PROJECT_ID=fall25oose-team-jay

# Keep existing OAuth configs
GOOGLE_CLIENT_ID=521832403308-4pa3tegb1t1599tv85qq63c8rdno2noq.apps.googleusercontent.com
```

## Step 4: Update Social Login Component

The Firebase integration is already set up! You can now use Firebase Authentication instead of direct OAuth.

### Option A: Use Firebase (Recommended)

Firebase handles all the OAuth complexity for you. Update `social-login-buttons.tsx` to use Firebase:

```typescript
import { completeFirebaseAuth } from '@/lib/firebase-auth';

// In handleGoogleSignIn:
const result = await completeFirebaseAuth('google');
// result.backendResponse contains your profile info
```

### Option B: Keep Direct OAuth

You can keep using the current direct OAuth implementation - both will work!

## Step 5: Configure Authorized Domains

1. In Firebase Console → **Authentication** → **Settings** → **Authorized domains**
2. Make sure `localhost` is listed (it should be by default)
3. For production, add your domain

## Step 6: Test the Integration

1. Restart your development servers:
   ```bash
   # Stop current servers (Ctrl+C)
   cd events-app
   ./start-fullstack.sh
   ```

2. Navigate to `http://localhost:3000/signup`
3. Click "Continue with Google"
4. You should see Firebase's Google sign-in popup
5. After signing in, you'll be authenticated and redirected

## Benefits of Using Firebase Authentication

✅ **Simplified OAuth Flow**: Firebase handles all the OAuth complexity
✅ **Built-in Security**: Firebase manages token refresh and security
✅ **Multiple Providers**: Easy to add Google, Facebook, Apple, etc.
✅ **User Management**: Firebase Console provides user management UI
✅ **Email/Password**: Can also add email/password authentication
✅ **Phone Auth**: Can add phone number authentication
✅ **Token Management**: Automatic token refresh

## Firebase vs Direct OAuth

### Firebase Authentication (Recommended)
- ✅ Easier to set up
- ✅ Built-in user management
- ✅ Automatic token refresh
- ✅ Multiple providers with one SDK
- ✅ Better error handling

### Direct OAuth
- ✅ More control
- ✅ No dependency on Firebase
- ✅ Direct integration with your backend

## Troubleshooting

### Error: "Firebase: Error (auth/unauthorized-domain)"
**Solution**: Add your domain to Firebase Console → Authentication → Settings → Authorized domains

### Error: "Firebase: Error (auth/popup-blocked)"
**Solution**: Allow popups in your browser, or use redirect flow instead of popup

### Error: "Firebase: Error (auth/operation-not-allowed)"
**Solution**: Enable the provider in Firebase Console → Authentication → Sign-in method

### Error: "Firebase: Error (auth/invalid-api-key)"
**Solution**: Check that `NEXT_PUBLIC_FIREBASE_API_KEY` is correct in `.env.local`

## Next Steps

1. ✅ Get Firebase config from Firebase Console
2. ✅ Add config to `.env.local`
3. ✅ Enable authentication providers
4. ✅ Test sign-in flow
5. ⬜ (Optional) Add email/password authentication
6. ⬜ (Optional) Add phone number authentication
7. ⬜ (Optional) Set up Firebase user profile sync with your backend

## Firebase Console Links

- **Project**: https://console.firebase.google.com/project/fall25oose-team-jay
- **Authentication**: https://console.firebase.google.com/project/fall25oose-team-jay/authentication
- **Project Settings**: https://console.firebase.google.com/project/fall25oose-team-jay/settings/general

