#!/usr/bin/env python3
"""
Script to verify Supabase connection string format.
This helps diagnose "Tenant or user not found" errors.
"""

import os
import sys
from urllib.parse import urlparse, parse_qs

def verify_connection_string(conn_str):
    """Verify that a Supabase connection string has the correct format."""
    print("=" * 60)
    print("Verifying Supabase Connection String Format")
    print("=" * 60)
    print()
    
    if not conn_str:
        print("❌ ERROR: Connection string is empty!")
        return False
    
    # Parse the connection string
    try:
        parsed = urlparse(conn_str)
    except Exception as e:
        print(f"❌ ERROR: Failed to parse connection string: {e}")
        return False
    
    # Check protocol
    if parsed.scheme not in ['postgresql', 'postgres']:
        print(f"⚠️  WARNING: Scheme is '{parsed.scheme}', expected 'postgresql' or 'postgres'")
    
    # Check host
    host = parsed.hostname or ""
    if "pooler.supabase.com" not in host:
        print(f"⚠️  WARNING: Host '{host}' doesn't look like a Supabase pooler")
    else:
        print(f"✅ Host: {host}")
    
    # Check port
    port = parsed.port
    if port == 6543:
        print(f"✅ Port: {port} (Transaction mode - correct for server apps)")
    elif port == 5432:
        print(f"⚠️  WARNING: Port {port} (Session mode - very limited connections)")
        print("   Consider switching to Transaction mode (port 6543)")
    else:
        print(f"⚠️  WARNING: Port {port} (unexpected port)")
    
    # Check username format (most important!)
    username = parsed.username or ""
    if not username:
        print("❌ ERROR: No username found in connection string!")
        return False
    
    if username.startswith("postgres."):
        # Transaction mode format: postgres.[project-ref]
        parts = username.split(".", 1)
        if len(parts) == 2 and parts[1]:
            print(f"✅ Username format: {username} (Transaction mode format - correct!)")
            print(f"   Project reference: {parts[1]}")
        else:
            print(f"⚠️  WARNING: Username '{username}' starts with 'postgres.' but format may be incomplete")
    elif username == "postgres":
        print(f"⚠️  WARNING: Username is just 'postgres' (Session mode format)")
        print("   For Transaction mode (port 6543), username should be 'postgres.[project-ref]'")
        print("   This is likely the cause of 'Tenant or user not found' error!")
        return False
    else:
        print(f"⚠️  WARNING: Username '{username}' doesn't match expected format")
        print("   For Transaction mode, expected: 'postgres.[project-ref]'")
        if port == 6543:
            print("   This is likely the cause of 'Tenant or user not found' error!")
            return False
    
    # Check password
    password = parsed.password
    if not password:
        print("❌ ERROR: No password found in connection string!")
        return False
    else:
        print(f"✅ Password: {'*' * min(len(password), 20)} (present)")
    
    # Check database
    database = parsed.path.lstrip('/') if parsed.path else ""
    if database in ['postgres', '']:
        print(f"✅ Database: {database or 'postgres (default)'}")
    else:
        print(f"⚠️  WARNING: Database '{database}' (expected 'postgres')")
    
    # Check query parameters
    params = parse_qs(parsed.query)
    if 'sslmode' in params:
        sslmode = params['sslmode'][0]
        if sslmode == 'require':
            print(f"✅ SSL mode: {sslmode}")
        else:
            print(f"⚠️  WARNING: SSL mode is '{sslmode}' (recommended: 'require')")
    else:
        print("⚠️  WARNING: No sslmode parameter (recommended: ?sslmode=require)")
    
    print()
    print("=" * 60)
    
    # Final verdict
    if port == 6543 and username.startswith("postgres."):
        print("✅ Connection string format looks correct for Transaction mode!")
        print()
        print("If you're still getting 'Tenant or user not found' errors:")
        print("1. Double-check you copied the ENTIRE string from Supabase Dashboard")
        print("2. Make sure you selected 'Transaction' mode, not 'Session' mode")
        print("3. Verify the connection string in Heroku: heroku config:get DATABASE_URL")
        print("4. Check that your Supabase project is active (not paused)")
        return True
    elif port == 5432:
        print("⚠️  Connection string is using Session mode (port 5432)")
        print("   This has very limited connections. Switch to Transaction mode (port 6543)")
        return False
    else:
        print("❌ Connection string format has issues - see warnings above")
        return False


if __name__ == "__main__":
    # Get connection string from environment or command line
    if len(sys.argv) > 1:
        conn_str = sys.argv[1]
    else:
        conn_str = os.getenv("DATABASE_URL")
    
    if not conn_str:
        print("Usage: python verify_supabase_connection.py [CONNECTION_STRING]")
        print("   Or set DATABASE_URL environment variable")
        print()
        print("To check Heroku config:")
        print("  heroku config:get DATABASE_URL | python verify_supabase_connection.py")
        sys.exit(1)
    
    # Mask password for display
    if "@" in conn_str:
        parts = conn_str.split("@")
        if len(parts) == 2 and ":" in parts[0]:
            user_pass = parts[0].split(":")
            if len(user_pass) == 2:
                masked = f"{user_pass[0]}:{'*' * 10}@{parts[1]}"
                print(f"Checking connection string: {masked}")
                print()
    
    success = verify_connection_string(conn_str)
    sys.exit(0 if success else 1)

