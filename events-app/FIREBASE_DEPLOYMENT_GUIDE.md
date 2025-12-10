# Firebase Authentication - Deployment Guide

## Problem: Firebase Works Locally but Fails in Production

If Firebase authentication works locally but shows "500 Internal Server Error" in production, it's usually due to missing or incorrect environment variables.

## Solution: Set Environment Variables in Production

### Required Environment Variables

You must set these environment variables in your deployment platform:

1. **FIREBASE_PROJECT_ID** - Your Firebase project ID
2. **FIREBASE_API_KEY** - Your Firebase Web API Key

### How to Get Firebase Configuration

1. Go to [Firebase Console](https://console.firebase.google.com/)
2. Select your project: `fall25oose-team-jay`
3. Click the gear icon ⚙️ → **Project settings**
4. Scroll to **Your apps** section
5. Find your Web app (or create one if needed)
6. Copy the following values:
   - **Project ID**: This is your `FIREBASE_PROJECT_ID`
   - **Web API Key**: This is your `FIREBASE_API_KEY` (starts with `AIza...`)

### Setting Environment Variables by Platform

#### Heroku

```bash
# Set Firebase environment variables
heroku config:set FIREBASE_PROJECT_ID=fall25oose-team-jay
heroku config:set FIREBASE_API_KEY=AIzaSyDfj1kCwX4YMEaROEV3XssAAdAYbPz90eg

# Verify they're set
heroku config:get FIREBASE_PROJECT_ID
heroku config:get FIREBASE_API_KEY
```

Or via Heroku Dashboard:
1. Go to your app → **Settings**
2. Click **Reveal Config Vars**
3. Add:
   - Key: `FIREBASE_PROJECT_ID`, Value: `fall25oose-team-jay`
   - Key: `FIREBASE_API_KEY`, Value: `AIzaSyDfj1kCwX4YMEaROEV3XssAAdAYbPz90eg`

#### Render

1. Go to your service → **Environment**
2. Add environment variables:
   - `FIREBASE_PROJECT_ID` = `fall25oose-team-jay`
   - `FIREBASE_API_KEY` = `AIzaSyDfj1kCwX4YMEaROEV3XssAAdAYbPz90eg`
3. Click **Save Changes**
4. Redeploy your service

#### Railway

1. Go to your project → **Variables**
2. Add:
   - `FIREBASE_PROJECT_ID` = `fall25oose-team-jay`
   - `FIREBASE_API_KEY` = `AIzaSyDfj1kCwX4YMEaROEV3XssAAdAYbPz90eg`
3. Save and redeploy

#### Vercel

1. Go to your project → **Settings** → **Environment Variables**
2. Add:
   - `FIREBASE_PROJECT_ID` = `fall25oose-team-jay`
   - `FIREBASE_API_KEY` = `AIzaSyDfj1kCwX4YMEaROEV3XssAAdAYbPz90eg`
3. Select **Production** environment
4. Save and redeploy

#### Docker / Kubernetes

Add to your environment configuration:

```yaml
environment:
  - FIREBASE_PROJECT_ID=fall25oose-team-jay
  - FIREBASE_API_KEY=AIzaSyDfj1kCwX4YMEaROEV3XssAAdAYbPz90eg
```

### Verify Configuration

After setting environment variables, check your deployment logs:

```bash
# Heroku
heroku logs --tail

# Look for these log messages:
# - "Using default Firebase API key" (warning - means env var not set)
# - "FIREBASE_PROJECT_ID is not set" (error - means env var missing)
```

### Common Issues

#### 1. Environment Variables Not Set

**Symptom**: Error message mentions "Firebase configuration error" or "FIREBASE_PROJECT_ID not set"

**Solution**: Make sure you've set both `FIREBASE_PROJECT_ID` and `FIREBASE_API_KEY` in your deployment platform

#### 2. Network/Firewall Issues

**Symptom**: Error message mentions "Network error connecting to Firebase"

**Solution**: 
- Ensure your deployment platform allows outbound HTTPS connections
- Check firewall rules allow connections to:
  - `identitytoolkit.googleapis.com`
  - `oauth2.googleapis.com`

#### 3. Wrong API Key

**Symptom**: "Invalid Firebase token" or "401 Unauthorized"

**Solution**: 
- Verify you're using the **Web API Key** (not the Server Key)
- Make sure the API key matches your Firebase project
- Check that the API key hasn't been restricted in Firebase Console

#### 4. CORS Issues

**Symptom**: Frontend can't reach backend, or CORS errors

**Solution**: 
- Set `CORS_ORIGINS` environment variable to your frontend domain
- Example: `CORS_ORIGINS=https://your-app.herokuapp.com,https://yourdomain.com`

### Testing After Deployment

1. **Check Backend Health**:
   ```bash
   curl https://your-backend-url.com/healthz
   ```

2. **Test Firebase Auth Endpoint** (from backend logs):
   - Try logging in from your frontend
   - Check backend logs for detailed error messages
   - The improved error handling will now show specific issues

3. **Verify Environment Variables**:
   ```bash
   # Heroku
   heroku run python -c "import os; print('FIREBASE_PROJECT_ID:', os.getenv('FIREBASE_PROJECT_ID')); print('FIREBASE_API_KEY:', os.getenv('FIREBASE_API_KEY')[:10] + '...' if os.getenv('FIREBASE_API_KEY') else 'NOT SET')"
   ```

### Security Notes

⚠️ **Important**: 
- Never commit API keys to git
- Use environment variables, not hardcoded values
- Rotate API keys if they're exposed
- Restrict API keys in Firebase Console to specific domains/IPs for production

### Additional Resources

- [Firebase Console](https://console.firebase.google.com/)
- [Firebase Authentication Docs](https://firebase.google.com/docs/auth)
- [Environment Variables Best Practices](https://12factor.net/config)

