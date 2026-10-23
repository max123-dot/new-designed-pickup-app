"""
Supabase Storage Setup Script
Automatically creates the receipts bucket and configures policies
"""

import os
from supabase import create_client, Client
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Get Supabase credentials
SUPABASE_URL = os.getenv('SUPABASE_URL')
SUPABASE_KEY = os.getenv('SUPABASE_KEY')
BUCKET_NAME = os.getenv('SUPABASE_STORAGE_BUCKET', 'receipts')

if not SUPABASE_URL or not SUPABASE_KEY:
    print("❌ Error: SUPABASE_URL and SUPABASE_KEY must be set in .env file")
    print("\nPlease update your .env file with:")
    print("  SUPABASE_URL=https://xxxxxxxxxxxxx.supabase.co")
    print("  SUPABASE_KEY=your_supabase_anon_or_service_key")
    exit(1)

if SUPABASE_KEY == "YOUR_SUPABASE_ANON_KEY_HERE":
    print("❌ Error: Please update SUPABASE_KEY in .env with your actual API key")
    print("\nTo get your API key:")
    print("  1. Go to https://supabase.com/dashboard")
    print("  2. Select your project")
    print("  3. Go to Settings → API")
    print("  4. Copy the 'anon' or 'service_role' key")
    print("  5. Update .env file: SUPABASE_KEY=your_actual_key")
    exit(1)

print(f"🔗 Connecting to Supabase: {SUPABASE_URL}")

# Initialize Supabase client
try:
    supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
    print("✅ Connected to Supabase successfully")
except Exception as e:
    print(f"❌ Failed to connect to Supabase: {e}")
    exit(1)

# Step 1: Create the storage bucket
print(f"\n📦 Creating storage bucket: '{BUCKET_NAME}'...")
try:
    # Check if bucket already exists
    buckets = supabase.storage.list_buckets()
    bucket_exists = any(bucket['name'] == BUCKET_NAME for bucket in buckets)
    
    if bucket_exists:
        print(f"ℹ️  Bucket '{BUCKET_NAME}' already exists")
    else:
        # Create the bucket (private for security)
        supabase.storage.create_bucket(
            BUCKET_NAME,
            options={
                "public": False,  # Private bucket - requires authentication
                "file_size_limit": 16777216,  # 16MB limit
                "allowed_mime_types": ["image/jpeg", "image/png", "image/jpg", "image/webp"]
            }
        )
        print(f"✅ Created bucket '{BUCKET_NAME}' successfully")
except Exception as e:
    print(f"⚠️  Bucket creation: {e}")
    print("   (This is okay if the bucket already exists)")

# Step 2: Test bucket access
print(f"\n🧪 Testing bucket access...")
try:
    # Try to list files in the bucket
    files = supabase.storage.from_(BUCKET_NAME).list()
    print(f"✅ Bucket is accessible (contains {len(files)} files)")
except Exception as e:
    print(f"⚠️  Bucket access test: {e}")

# Step 3: Display policy setup instructions
print("\n" + "="*70)
print("📋 STORAGE POLICIES SETUP")
print("="*70)
print("\nYou need to add these policies in the Supabase dashboard:")
print("\n1. Go to: https://supabase.com/dashboard")
print("2. Select your project")
print("3. Navigate to: Storage → Policies")
print("4. Select the 'receipts' bucket")
print("5. Add the following policies:\n")

print("─" * 70)
print("POLICY 1: Authenticated Read Access (SELECT)")
print("─" * 70)
print("Policy Name: Authenticated read access for receipts")
print("Operation:   SELECT")
print("Roles:       anon, authenticated")
print("SQL Policy:  true")
print()

print("─" * 70)
print("POLICY 2: Authenticated Upload (INSERT)")
print("─" * 70)
print("Policy Name: Allow authenticated uploads")
print("Operation:   INSERT")
print("Roles:       anon, authenticated")
print("SQL Policy:  true")
print()

print("─" * 70)
print("OPTIONAL POLICY 3: Authenticated Update (UPDATE)")
print("─" * 70)
print("Policy Name: Allow authenticated updates")
print("Operation:   UPDATE")
print("Roles:       anon, authenticated")
print("SQL Policy:  true")
print()

print("─" * 70)
print("OPTIONAL POLICY 4: Authenticated Delete (DELETE)")
print("─" * 70)
print("Policy Name: Allow authenticated deletes")
print("Operation:   DELETE")
print("Roles:       anon, authenticated")
print("SQL Policy:  true")
print()

print("="*70)
print("✨ Setup Complete!")
print("="*70)
print("\nNext steps:")
print("  1. Add the policies above in the Supabase dashboard")
print("  2. Run the application: python app.py")
print("  3. Test receipt upload with an image")
print()
print("For detailed instructions, see: SUPABASE_STORAGE_SETUP.md")
