# Quick Guide: Get Firebase Configuration

## Step 1: Get Your Firebase Config

1. **Go to Firebase Console**: https://console.firebase.google.com/project/fall25oose-team-jay

2. **Open Project Settings**:
   - Click the gear icon ⚙️ (top left)
   - Click **Project settings**

3. **Find Your Web App**:
   - Scroll down to **Your apps** section
   - If you see a web app (</> icon), click on it
   - If you don't have one, click **Add app** → **Web** (</> icon)

4. **Copy the Config**:
   - You'll see a code snippet like this:
   ```javascript
   const firebaseConfig = {
     apiKey: "AIzaSy...",
     authDomain: "fall25oose-team-jay.firebaseapp.com",
     projectId: "fall25oose-team-jay",
     storageBucket: "fall25oose-team-jay.appspot.com",
     messagingSenderId: "123456789",
     appId: "1:123456789:web:abcdef123456"
   };
   ```

## Step 2: Add to Environment File

Add these to `events-app/frontend/.env.local`:

```bash
# Firebase Configuration
NEXT_PUBLIC_FIREBASE_API_KEY=AIzaSy... (your apiKey)
NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN=fall25oose-team-jay.firebaseapp.com
NEXT_PUBLIC_FIREBASE_PROJECT_ID=fall25oose-team-jay
NEXT_PUBLIC_FIREBASE_STORAGE_BUCKET=fall25oose-team-jay.appspot.com
NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID=123456789 (your messagingSenderId)
NEXT_PUBLIC_FIREBASE_APP_ID=1:123456789:web:abcdef123456 (your appId)
```

## Step 3: Enable Authentication Providers

1. Go to **Authentication** → **Sign-in method**
2. Enable **Google**:
   - Click on Google
   - Toggle **Enable**
   - Click **Save**

3. (Optional) Enable **Facebook** and **Apple** the same way

## Step 4: Update Your Code (Optional)

You can now use Firebase Authentication instead of direct OAuth:

**Option A: Use Firebase (Recommended)**
- Import `SocialLoginButtonsFirebase` instead of `SocialLoginButtons`
- Firebase handles all OAuth complexity

**Option B: Keep Direct OAuth**
- Keep using `SocialLoginButtons`
- Both will work!

## That's It!

After adding the config, restart your dev server and test the sign-in!

