# Deployment Troubleshooting Guide

## Common 500 Internal Server Errors

### 1. `/api/interests` Returns 500 Error

**Error**: `GET /api/interests 500 (Internal Server Error)`

**Possible Causes**:

#### A. Database Connection Issue
- **Symptom**: Error mentions "Database connection failed" or "could not connect"
- **Solution**: 
  1. Verify `DATABASE_URL` is set in your deployment platform
  2. Check database credentials are correct
  3. Ensure database is accessible from your deployment (firewall/network rules)
  4. For Supabase: Check connection string format and SSL mode

#### B. Database Schema Not Initialized
- **Symptom**: Error mentions "relation 'interests' does not exist" or "table does not exist"
- **Solution**: 
  1. Run database migrations on your production database
  2. Check that migrations have been applied:
     ```sql
     SELECT tablename FROM pg_tables WHERE schemaname = 'app';
     ```
  3. Ensure the `interests` table exists:
     ```sql
     SELECT * FROM app.interests LIMIT 1;
     ```

#### C. Missing Environment Variables
- **Symptom**: Error mentions "DATABASE_URL environment variable is required"
- **Solution**: Set `DATABASE_URL` in your deployment platform's environment variables

### 2. Firebase Authentication 500 Error

See `FIREBASE_DEPLOYMENT_GUIDE.md` for detailed instructions.

### Quick Diagnostic Steps

1. **Check Backend Logs**:
   ```bash
   # Heroku
   heroku logs --tail
   
   # Look for specific error messages that will now include:
   # - "Database connection failed"
   # - "Database table 'interests' does not exist"
   # - "DATABASE_URL environment variable is required"
   ```

2. **Test Database Connection**:
   ```bash
   # Heroku
   heroku run python -c "from backend.db import engine; print('DB OK' if engine else 'DB FAILED')"
   ```

3. **Check Environment Variables**:
   ```bash
   # Heroku
   heroku config:get DATABASE_URL
   heroku config:get FIREBASE_PROJECT_ID
   heroku config:get FIREBASE_API_KEY
   ```

4. **Test Health Endpoint**:
   ```bash
   curl https://your-backend-url.com/healthz
   # Should return: {"ok":true,"db":1,"db_latency_ms":...}
   ```

### Database Migration Checklist

If the `interests` table doesn't exist, you need to run migrations:

1. **Check which migrations exist**:
   ```bash
   ls events-app/backend/migrations/
   ```

2. **Run migrations on production database**:
   ```bash
   # Connect to production database
   psql $DATABASE_URL
   
   # Or use a migration tool
   # For Supabase, you can run SQL migrations via the dashboard
   ```

3. **Key migrations to ensure are applied**:
   - `001_add_user_profiles_and_interests.sql` - Creates `interests` table
   - `mini_categories.sql` - Seeds interest categories

### Environment Variables Checklist

Ensure these are set in your deployment:

**Required**:
- `DATABASE_URL` - PostgreSQL connection string
- `FIREBASE_PROJECT_ID` - Firebase project ID
- `FIREBASE_API_KEY` - Firebase Web API key

**Optional but Recommended**:
- `CORS_ORIGINS` - Your frontend domain(s)
- `TICKETMASTER_API_KEY` - For event ingestion
- `EVENTBRITE_API_KEY` - For event ingestion

### Network/Firewall Issues

If you see connection timeouts or network errors:

1. **Check outbound connections are allowed**:
   - Your deployment platform must allow HTTPS outbound connections
   - Some platforms restrict outbound connections by default

2. **Verify database accessibility**:
   - For Supabase: Check IP allowlist (if enabled)
   - For self-hosted: Check firewall rules

3. **Test connectivity**:
   ```bash
   # From your deployment platform
   curl https://identitytoolkit.googleapis.com
   # Should not return connection errors
   ```

### Getting More Detailed Error Information

The improved error handling will now provide specific error messages:

- **Database errors**: Will show if table doesn't exist, connection failed, etc.
- **Firebase errors**: Will show if API key is missing, network issues, etc.
- **Configuration errors**: Will show which environment variables are missing

Check your deployment logs after making a request to see the detailed error message.

