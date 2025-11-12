# Firebase Email/Password Authentication Setup

## ✅ What Was Done

1. **Added Username Field to Signup/Login Pages**
   - Signup page now requires username, email, and password
   - Login page shows username field when in "Create Account" mode

2. **Integrated Firebase Email/Password Authentication**
   - Signup: Uses `createUserWithEmailAndPassword` from Firebase
   - Login: Uses `signInWithEmailAndPassword` from Firebase
   - All authentication now goes through Firebase

3. **Backend Integration**
   - Backend accepts Firebase ID tokens (same as OAuth tokens)
   - Added PATCH endpoint to update profile username
   - Backend creates/links profiles based on Firebase user email

## 🔧 Enable Email/Password in Firebase

**Important:** You need to enable Email/Password authentication in Firebase Console:

1. Go to: https://console.firebase.google.com/project/fall25oose-team-jay/authentication/providers

2. Click on **Email/Password**

3. Toggle **Enable**

4. Click **Save**

## 📋 How It Works

### Signup Flow:
1. User enters username, email, password
2. Frontend creates Firebase account with `createUserWithEmailAndPassword`
3. Frontend gets Firebase ID token
4. Frontend sends token to backend `/auth/google` endpoint (backend accepts Firebase tokens)
5. Backend verifies token and creates/links profile
6. Frontend updates profile with username via PATCH endpoint
7. User is logged in and redirected

### Login Flow:
1. User enters email and password
2. Frontend signs in with Firebase using `signInWithEmailAndPassword`
3. Frontend gets Firebase ID token
4. Frontend sends token to backend for verification
5. Backend returns existing profile
6. User is logged in and redirected

## 🎯 Benefits

- ✅ **Secure**: Firebase handles password hashing and security
- ✅ **Consistent**: Same authentication flow for OAuth and email/password
- ✅ **User Management**: Firebase Console provides user management UI
- ✅ **Password Reset**: Can easily add password reset functionality
- ✅ **Email Verification**: Can add email verification if needed

## 🚀 Next Steps

After enabling Email/Password in Firebase Console:
1. Test signup with username, email, password
2. Test login with email and password
3. Verify profile is created correctly in backend
4. Check Firebase Console to see users

## 📝 Notes

- Firebase ID tokens work with the existing `/auth/google` endpoint because Firebase tokens are compatible with Google's token verification
- Username is stored separately in the backend profile
- Password is never sent to backend - Firebase handles all password operations

