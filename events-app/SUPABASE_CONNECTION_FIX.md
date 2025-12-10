# Fix: Supabase Connection Pool Exhaustion

## Problem

Error: `MaxClientsInSessionMode: max clients reached - in Session mode max clients are limited to pool_size`

This happens when using Supabase's **Session mode** connection pooler (port 5432), which has very strict connection limits.

## Solution: Switch to Transaction Mode

Supabase offers two connection modes:

1. **Session Mode (port 5432)**: Limited to `pool_size` connections (very restrictive)
2. **Transaction Mode (port 6543)**: Better for serverless/server apps, allows more connections

### Steps to Fix

1. **Go to Supabase Dashboard**:
   - Navigate to: https://supabase.com/dashboard
   - Select your project
   - Go to **Settings** → **Database**

2. **Get Transaction Mode Connection String**:
   - Scroll to **Connection string** section
   - Select **"Transaction"** mode (NOT Session mode)
   - Copy the **entire connection string** exactly as shown
   - It should look like:
     ```
     postgresql://postgres.[project-ref]:[password]@aws-1-us-east-2.pooler.supabase.com:6543/postgres?sslmode=require
     ```
   - **CRITICAL**: The username MUST be in format `postgres.[project-ref]` (NOT just `postgres`)
   - Notice the port is **6543** (Transaction mode), not 5432 (Session mode)
   - **DO NOT** modify the connection string - use it exactly as provided by Supabase

3. **Update Your Deployment Environment Variable**:
   
   **Heroku**:
   ```bash
   heroku config:set DATABASE_URL="postgresql://postgres.[project-ref]:[password]@aws-1-us-east-2.pooler.supabase.com:6543/postgres?sslmode=require"
   ```
   
   **Render/Railway/Vercel**:
   - Go to your service → Environment Variables
   - Update `DATABASE_URL` with the Transaction mode connection string
   - Save and redeploy

4. **Verify the Change**:
   ```bash
   # Heroku
   heroku config:get DATABASE_URL
   # Should show port 6543, not 5432
   ```

5. **Redeploy Your Application**:
   - The app will automatically pick up the new DATABASE_URL
   - Or trigger a manual redeploy

## Why This Fixes It

- **Session Mode (5432)**: Max connections = pool_size (very limited, e.g., 2-5 connections)
- **Transaction Mode (6543)**: Much higher connection limits, better for server applications

## Current Configuration

After the fix, the code will automatically detect Transaction mode and use:
- `pool_size=3`
- `max_overflow=5`
- Total possible connections: 8 (much better than Session mode's 2-4)

## Alternative: If You Must Use Session Mode

If you absolutely must use Session mode, the code now automatically reduces to:
- `pool_size=2`
- `max_overflow=2`
- Total: 4 connections max

But **Transaction mode is strongly recommended** for production server applications.

## Verification

After switching to Transaction mode, check your logs:
- You should NOT see the "MaxClientsInSessionMode" error
- Connection pool warnings should disappear
- The app should handle concurrent requests better

## Troubleshooting "Tenant or user not found" Error

If you see `FATAL: Tenant or user not found` after switching to port 6543:

1. **Check the Username Format**:
   - Transaction mode requires: `postgres.[project-ref]`
   - Session mode uses: `postgres` (or just the project ref)
   - Make sure you copied the **Transaction mode** connection string, not Session mode

2. **Verify You Copied the Full String**:
   - The connection string from Supabase dashboard is complete and ready to use
   - Do NOT manually construct it - always copy from the dashboard
   - The format should include `postgres.[project-ref]` in the username

3. **Get a Fresh Connection String**:
   - Go back to Supabase Dashboard → Settings → Database
   - Make sure "Transaction" mode is selected
   - Click "Copy" button to get the full connection string
   - Paste it directly into your `DATABASE_URL` environment variable

4. **Check for Special Characters**:
   - If your password contains special characters, they may need URL encoding
   - The connection string from Supabase dashboard should already be properly encoded
   - If you manually edited it, special characters might break the connection

## Additional Notes

- The connection string format is **different** between Session and Transaction modes
- **Transaction mode username**: `postgres.[project-ref]` (required format)
- **Session mode username**: `postgres` or project ref only
- Always copy the connection string directly from Supabase dashboard - do not construct manually
- Transaction mode is designed for serverless/server apps and handles connection pooling better
- Session mode is better for long-lived client connections (like pgAdmin)

