# How to Fix Supabase Connection on Heroku

## Step-by-Step Instructions

### Step 1: Get Your Supabase Connection String

1. **Open Supabase Dashboard**:
   - Go to: https://supabase.com/dashboard
   - Sign in if needed

2. **Navigate to Your Project**:
   - Select your project from the list
   - If you don't have a project, create one first

3. **Go to Database Settings**:
   - Click on **Settings** (gear icon) in the left sidebar
   - Click on **Database** in the settings menu

4. **Get Transaction Mode Connection String**:
   - Scroll down to the **"Connection string"** section
   - You'll see a dropdown/tabs for different connection modes
   - **Select "Transaction" mode** (NOT Session mode)
   - The connection string will look like:
     ```
     postgresql://postgres.[project-ref]:[password]@aws-1-us-east-2.pooler.supabase.com:6543/postgres?sslmode=require
     ```
   - **Important**: Notice the port is **6543** (Transaction mode)
   - **Important**: The username is `postgres.[project-ref]` (not just `postgres`)
   - Click the **"Copy"** button to copy the entire connection string

### Step 2: Update Heroku Configuration

1. **Open Terminal**:
   - Make sure you're in your project directory (or any directory - doesn't matter for this command)

2. **Set the DATABASE_URL**:
   ```bash
   heroku config:set DATABASE_URL="[paste your connection string here]"
   ```
   
   **Example** (replace with your actual connection string):
   ```bash
   heroku config:set DATABASE_URL="postgresql://postgres.abcdefghijklmnop:your-password@aws-1-us-east-2.pooler.supabase.com:6543/postgres?sslmode=require"
   ```
   
   **Important Notes**:
   - Keep the quotes around the connection string
   - Replace `[paste your connection string here]` with the actual string you copied from Supabase
   - Don't add any spaces or line breaks

3. **Verify the Configuration**:
   ```bash
   heroku config:get DATABASE_URL
   ```
   
   This should show your connection string. Check that:
   - Port is **6543** (Transaction mode)
   - Username contains `postgres.[project-ref]` format
   - Host is `pooler.supabase.com` or similar

### Step 3: Redeploy Your Application

Heroku will automatically detect the config change, but you can trigger a redeploy:

**Option A: Automatic (Recommended)**:
- Heroku will automatically restart your dynos when config changes
- Wait 1-2 minutes for the restart

**Option B: Manual Redeploy**:
```bash
# Commit any pending changes first
git add .
git commit -m "Update database connection configuration"

# Push to Heroku (this triggers a redeploy)
git push heroku main
```

**Option C: Restart Dynos Manually**:
```bash
heroku restart
```

### Step 4: Verify It's Working

1. **Check Heroku Logs**:
   ```bash
   heroku logs --tail
   ```
   
   Look for:
   - No "Tenant or user not found" errors
   - No "MaxClientsInSessionMode" errors
   - Successful database connections

2. **Test Your Application**:
   - Open your Heroku app URL in a browser
   - Try to log in or access features that require database access
   - Check browser console for errors

3. **Test the API Directly**:
   ```bash
   curl https://your-app-name.herokuapp.com/api/healthz
   ```
   
   Should return: `{"ok":true,"db":1,"db_latency_ms":X.XX}`

## Troubleshooting

### Error: "Tenant or user not found" still appears

**Possible Causes**:
1. **Wrong connection string format**: Make sure you copied the **Transaction mode** string, not Session mode
2. **Username format incorrect**: Should be `postgres.[project-ref]`, not just `postgres`
3. **Password contains special characters**: The connection string from Supabase should already be URL-encoded

**Solution**:
- Go back to Supabase Dashboard
- Make absolutely sure "Transaction" mode is selected
- Copy the connection string again
- Update Heroku config again

### Error: "MaxClientsInSessionMode"

**Cause**: You're still using Session mode (port 5432) instead of Transaction mode (port 6543)

**Solution**:
- Verify your `DATABASE_URL` uses port **6543**, not 5432
- Get a fresh Transaction mode connection string from Supabase

### Error: "connection refused" or "could not connect"

**Possible Causes**:
1. Database is paused (free tier Supabase pauses after inactivity)
2. Network/firewall issues
3. Wrong host/port

**Solution**:
- Check Supabase Dashboard to see if your project is active
- Verify the connection string host and port match what's in Supabase Dashboard
- Try the connection string in a local PostgreSQL client to test connectivity

### How to Check Current Heroku Config

```bash
# See all config variables
heroku config

# See just DATABASE_URL
heroku config:get DATABASE_URL

# See DATABASE_URL with sensitive parts hidden
heroku config:get DATABASE_URL | sed 's/:[^@]*@/:***@/'
```

## Quick Reference

**Supabase Dashboard**: https://supabase.com/dashboard  
**Heroku Dashboard**: https://dashboard.heroku.com/apps  
**Heroku CLI Docs**: https://devcenter.heroku.com/articles/config-vars

## Summary Checklist

- [ ] Opened Supabase Dashboard
- [ ] Selected Transaction mode (port 6543)
- [ ] Copied the full connection string
- [ ] Updated Heroku config with `heroku config:set DATABASE_URL="..."`
- [ ] Verified config with `heroku config:get DATABASE_URL`
- [ ] Restarted/redeployed the app
- [ ] Checked logs for errors
- [ ] Tested the application

Once all steps are complete, your database connection should work correctly!

