# 📋 Supabase Setup Checklist

Use this checklist to ensure your Supabase integration is complete and working.

## ✅ Pre-Setup (Already Done!)

- [x] Supabase project created
- [x] Database credentials added to `.env`
- [x] Storage credentials added to `.env`
- [x] Flask app configured to use Supabase
- [x] Storage module implemented (`storage.py`)
- [x] Database models defined (`models.py`)
- [x] Dependencies installed (`requirements.txt`)

## 📦 Storage Setup (Do This Now)

### Step 1: Create Storage Bucket
- [ ] Run `python setup_storage.py` to check bucket status
- [ ] If bucket doesn't exist:
  - [ ] Go to: https://supabase.com/dashboard/project/abrvscbccrjzrwyhgwpd/storage/buckets
  - [ ] Click "New bucket"
  - [ ] Name: `receipts`
  - [ ] Public: ✅ **YES** (important!)
  - [ ] Click "Create bucket"

### Step 2: Set Up Storage Policies
- [ ] Go to: https://supabase.com/dashboard/project/abrvscbccrjzrwyhgwpd/storage/policies
- [ ] Click "New Policy" for the `receipts` bucket
- [ ] Add these three policies:

#### Policy 1: Allow Public Uploads
```sql
CREATE POLICY "Allow public uploads"
ON storage.objects FOR INSERT
TO public
WITH CHECK (bucket_id = 'receipts');
```
- [ ] Policy 1 created ✅

#### Policy 2: Allow Public Read
```sql
CREATE POLICY "Allow public read access"
ON storage.objects FOR SELECT
TO public
USING (bucket_id = 'receipts');
```
- [ ] Policy 2 created ✅

#### Policy 3: Allow Public Delete (Optional)
```sql
CREATE POLICY "Allow public delete"
ON storage.objects FOR DELETE
TO public
USING (bucket_id = 'receipts');
```
- [ ] Policy 3 created ✅

### Step 3: Test Storage
- [ ] Run `python setup_storage.py` again
- [ ] Verify test upload succeeds
- [ ] Check that test file is cleaned up

## 🗄️ Database Setup

### Initialize Tables
- [ ] Run: `python -c "from app import app, db; app.app_context().push(); db.create_all(); print('✅ Tables created!')"`
- [ ] Verify tables created (should see 7 tables)

### Verify Connection
- [ ] Run: `python quick_check.py`
- [ ] Database connection: ✅
- [ ] Storage connection: ✅

## 🧪 Testing

### Test Database
- [ ] Run: `python test_db_connection.py` (if exists)
- [ ] Or run: `python quick_check.py`
- [ ] Verify connection successful

### Test Storage
- [ ] Run: `python setup_storage.py`
- [ ] Verify bucket exists
- [ ] Verify upload test passes

### Test Full App
- [ ] Run: `python app.py`
- [ ] Open: http://localhost:5000
- [ ] Try logging in (create admin user first if needed)
- [ ] Test file upload feature

## 🔐 Security (Optional but Recommended)

### Row Level Security (RLS)
- [ ] Go to: https://supabase.com/dashboard/project/abrvscbccrjzrwyhgwpd/auth/policies
- [ ] Enable RLS on sensitive tables:
  - [ ] `users` table
  - [ ] `receipts` table
  - [ ] `withdrawals` table
  - [ ] `product_payouts` table

### Environment Variables
- [ ] Verify `.env` is in `.gitignore`
- [ ] Never commit `.env` to git
- [ ] Use `.env.example` for documentation

## 📊 Monitoring Setup

### Supabase Dashboard
- [ ] Bookmark: https://supabase.com/dashboard/project/abrvscbccrjzrwyhgwpd
- [ ] Check database usage
- [ ] Check storage usage
- [ ] Review logs periodically

### App Logging
- [ ] Enable SQL logging (optional): `SQLALCHEMY_ECHO = True` in config
- [ ] Monitor console output for storage operations
- [ ] Set up error tracking (optional)

## 🚀 Deployment Checklist

### Before Deploying
- [ ] All tests pass
- [ ] Storage bucket created and configured
- [ ] Database tables created
- [ ] Environment variables set on hosting platform
- [ ] `.env` not committed to git

### Deployment Platform (e.g., Heroku)
- [ ] Set environment variables:
  - [ ] `DB_USERNAME`
  - [ ] `DB_PASSWORD`
  - [ ] `DB_HOST`
  - [ ] `DB_PORT`
  - [ ] `DB_NAME`
  - [ ] `SECRET_KEY`
  - [ ] `SUPABASE_URL`
  - [ ] `SUPABASE_KEY`
  - [ ] `SUPABASE_STORAGE_BUCKET`
- [ ] Deploy application
- [ ] Run database migrations (if using Alembic)
- [ ] Test deployed app

## 📚 Documentation Review

- [ ] Read `README_SUPABASE.md` (summary)
- [ ] Read `QUICK_START.md` (step-by-step guide)
- [ ] Skim `SUPABASE_SETUP_GUIDE.md` (comprehensive docs)
- [ ] Skim `ARCHITECTURE.md` (system design)

## 🎯 Final Verification

Run this complete verification:
```bash
python verify_supabase.py
```

Expected output:
- [x] Database: ✅ Connected
- [x] Storage: ✅ Connected
- [x] Flask App: ✅ Ready

## ✨ You're Done!

If all items are checked, your Supabase integration is complete! 🎉

### Next Steps:
1. Start your app: `python app.py`
2. Create admin user (if needed)
3. Start using the application
4. Monitor usage in Supabase dashboard

## 🆘 Troubleshooting

If something doesn't work:

1. **Check this checklist** - Did you miss a step?
2. **Run diagnostics**: `python setup_storage.py`
3. **Check logs** - Look for error messages
4. **Review docs** - See `SUPABASE_SETUP_GUIDE.md`
5. **Verify credentials** - Check `.env` file
6. **Test connection** - Run `python quick_check.py`

## 📞 Resources

- **Quick Start**: `QUICK_START.md`
- **Full Guide**: `SUPABASE_SETUP_GUIDE.md`
- **Architecture**: `ARCHITECTURE.md`
- **Supabase Docs**: https://supabase.com/docs
- **Dashboard**: https://supabase.com/dashboard/project/abrvscbccrjzrwyhgwpd

---

**Last Updated**: 2026-02-15
**Status**: Ready for setup ✅
