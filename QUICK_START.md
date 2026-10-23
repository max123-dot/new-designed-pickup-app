# 🎯 Quick Start: Supabase Integration

## ✅ Your App is Already Connected!

Your Flask application is **fully configured** to use Supabase. Here's what you need to do:

## 📋 Step 1: Verify Storage Bucket Exists

1. **Open Supabase Dashboard:**
   - Go to: https://supabase.com/dashboard/project/abrvscbccrjzrwyhgwpd/storage/buckets

2. **Check for 'receipts' bucket:**
   - If it exists: ✅ You're good!
   - If not: Click "New bucket" → Name it `receipts` → Make it **Public** → Create

## 🔐 Step 2: Set Up Storage Policies

1. **Go to Storage Policies:**
   - https://supabase.com/dashboard/project/abrvscbccrjzrwyhgwpd/storage/policies

2. **Add these policies for the 'receipts' bucket:**

### Policy 1: Allow Public Uploads
```sql
CREATE POLICY "Allow public uploads"
ON storage.objects FOR INSERT
TO public
WITH CHECK (bucket_id = 'receipts');
```

### Policy 2: Allow Public Read
```sql
CREATE POLICY "Allow public read"
ON storage.objects FOR SELECT
TO public
USING (bucket_id = 'receipts');
```

### Policy 3: Allow Public Delete (Optional)
```sql
CREATE POLICY "Allow public delete"
ON storage.objects FOR DELETE
TO public
USING (bucket_id = 'receipts');
```

## 🗄️ Step 3: Initialize Database Tables

Run this command to create all database tables:

```bash
python
```

Then in the Python shell:
```python
from app import app, db
with app.app_context():
    db.create_all()
    print("✅ Tables created!")
exit()
```

Or use this one-liner:
```bash
python -c "from app import app, db; app.app_context().push(); db.create_all(); print('✅ Tables created!')"
```

## 🧪 Step 4: Test Your Connection

Run the quick check:
```bash
python quick_check.py
```

This will verify:
- ✅ Database connection
- ✅ Storage API access
- ✅ Bucket existence

## 🚀 Step 5: Run Your Application

```bash
python app.py
```

Then open: http://localhost:5000

## 📝 What's Already Working

### Database Features ✅
- User authentication
- Center management
- Product catalog
- Inventory tracking
- Receipt management
- Payout calculations
- Withdrawal records

### Storage Features ✅
- Receipt image uploads
- Automatic file organization by center
- Public URL generation
- Image deletion
- File listing

## 🔧 How It Works

### Database Connection
Your app uses **SQLAlchemy** to connect to Supabase PostgreSQL:
- Connection pooler: `aws-1-eu-west-1.pooler.supabase.com:6543`
- SSL enabled
- Auto-reconnect configured

### Storage Connection
Your app uses **HTTP API** to connect to Supabase Storage:
- Direct REST API calls (no SDK issues)
- Automatic file naming: `center_{id}/{timestamp}_{filename}`
- Public URLs for easy access

## 📂 Key Files

- **`.env`** - Your Supabase credentials (already configured!)
- **`config.py`** - Loads and validates configuration
- **`models.py`** - Database table definitions
- **`storage.py`** - Storage upload/download functions
- **`app.py`** - Main Flask application

## 🎨 Example: Upload a Receipt

The upload is already implemented in your app! Here's how it works:

1. Manager logs in
2. Goes to "Upload Receipt"
3. Fills in customer details
4. Selects products from inventory
5. Uploads receipt image
6. Image is automatically saved to Supabase Storage
7. Receipt record is saved to database with image URL

## 🆘 Troubleshooting

### "receipts bucket not found"
→ Create the bucket in Supabase dashboard (Step 1)

### "Upload failed: 403"
→ Set up storage policies (Step 2)

### "No tables found"
→ Run `db.create_all()` (Step 3)

### "Connection refused"
→ Check if Supabase project is active

## 📚 Learn More

- **Full Guide:** See `SUPABASE_SETUP_GUIDE.md`
- **Supabase Docs:** https://supabase.com/docs
- **Your Dashboard:** https://supabase.com/dashboard/project/bsfdmaqicjjkaqpzeppi

## ✨ You're All Set!

Your app is ready to use Supabase for:
- 🗄️ PostgreSQL database
- 📦 File storage
- 🔐 Secure connections
- 🚀 Production-ready setup

Just complete the 5 steps above and you're good to go! 🎉
