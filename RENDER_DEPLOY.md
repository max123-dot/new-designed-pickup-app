# Emiral Pickup Hub - Render Deployment Guide

## Why Render?

Render is perfect for Flask applications because:
- ✅ **Free tier available** with PostgreSQL database included
- ✅ **Easy deployment** from GitHub
- ✅ **Automatic deploys** on git push
- ✅ **Built-in PostgreSQL** database
- ✅ **No cold starts** (unlike serverless)
- ✅ **Persistent connections** work properly

## Quick Deploy to Render

### Step 1: Create a Render Account

1. Go to [render.com](https://render.com)
2. Sign up with your GitHub account

### Step 2: Deploy from GitHub

#### Option A: Using render.yaml (Automated - Recommended)

1. **Create New Blueprint**:
   - In Render Dashboard, click "New +" → "Blueprint"
   - Connect your GitHub repository: `egbuniweemilia493-ai/emiralpickupstore`
   - Render will automatically detect `render.yaml`
   - Click "Apply"

2. **Configure Environment Variables**:
   After the blueprint is created, go to your web service and add:
   
   ```
   SUPABASE_URL=your_supabase_project_url
   SUPABASE_KEY=your_supabase_anon_key
   SECRET_KEY=auto_generated_by_render
   FLASK_ENV=production
   ```

   **Where to find Supabase values:**
   - Go to [supabase.com](https://supabase.com) → Your Project
   - Settings → API
   - Copy `URL` and `anon/public` key

#### Option B: Manual Setup

1. **Create Web Service**:
   - Click "New +" → "Web Service"
   - Connect your GitHub repository: `egbuniweemilia493-ai/emiralpickupstore`
   - Configure:
     - **Name**: `emiral-pickup-hub`
     - **Environment**: `Python 3`
     - **Build Command**: `pip install -r requirements.txt`
     - **Start Command**: `gunicorn app:app`

2. **Create PostgreSQL Database**:
   - Click "New +" → "PostgreSQL"
   - **Name**: `emiral-db`
   - **Database**: `emiral_pickup_hub`
   - **User**: `emiral_user`
   - Select **Free** tier
   - Click "Create Database"

3. **Link Database to Web Service**:
   - Go to your web service → "Environment"
   - Add environment variable:
     - **Key**: `DATABASE_URL`
     - **Value**: Copy the "Internal Database URL" from your PostgreSQL database

4. **Add Other Environment Variables**:
   ```
   SUPABASE_URL=your_supabase_project_url
   SUPABASE_KEY=your_supabase_anon_key
   SECRET_KEY=generate_random_secret_here
   FLASK_ENV=production
   ```

### Step 3: Initialize Database

After your first deployment:

1. **Go to your Render PostgreSQL database**
2. Click "Connect" → "External Connection"
3. Use the PSQL command or any PostgreSQL client
4. Run the migration:
   ```sql
   -- Copy and paste contents from migrations/001_initial_schema.sql
   ```

**OR** use Render Shell:

1. Go to your web service → "Shell" tab
2. Run:
   ```bash
   python
   >>> from app import app, init_db
   >>> with app.app_context():
   ...     init_db()
   >>> exit()
   ```

### Step 4: Set Up Supabase Storage

1. **Go to Supabase Dashboard** → Storage
2. **Create bucket**:
   - Name: `receipts`
   - Public bucket: **Yes** (or configure policies)
3. **Set up policies** (if private):
   - Allow authenticated uploads
   - Allow public reads

## Environment Variables Reference

| Variable | Description | Where to Find |
|----------|-------------|---------------|
| `DATABASE_URL` | PostgreSQL connection | Render PostgreSQL → Connect → Internal Database URL |
| `SUPABASE_URL` | Supabase project URL | Supabase → Settings → API → Project URL |
| `SUPABASE_KEY` | Supabase anon key | Supabase → Settings → API → Project API keys → anon/public |
| `SECRET_KEY` | Flask secret key | Generate: `python -c "import secrets; print(secrets.token_hex(32))"` |
| `FLASK_ENV` | Environment | Set to `production` |

## Default Login Credentials

After deployment and database initialization:

- **Super Admin**: 
  - Username: `admin`
  - Password: `admin123`

- **Manager**: 
  - Username: `manager`
  - Password: `manager123`

**⚠️ IMPORTANT**: Change these passwords immediately after first login!

## Troubleshooting

### Database Connection Issues

If you see database connection errors:

1. **Check DATABASE_URL format**:
   - Should start with `postgresql://`
   - Use the "Internal Database URL" from Render (not External)

2. **Verify database is running**:
   - Go to Render Dashboard → Your PostgreSQL database
   - Check status is "Available"

3. **Check migrations ran**:
   - Use Render Shell to verify tables exist
   - Re-run `init_db()` if needed

### Supabase Storage Issues

If image uploads fail:

1. **Verify bucket exists**:
   - Supabase Dashboard → Storage
   - Bucket name must be exactly `receipts`

2. **Check bucket is public** or has correct policies

3. **Verify environment variables**:
   - `SUPABASE_URL` and `SUPABASE_KEY` are set correctly

### Application Crashes

1. **Check Render Logs**:
   - Go to your web service → "Logs" tab
   - Look for error messages

2. **Common issues**:
   - Missing environment variables
   - Database not initialized
   - Wrong Python version

## Monitoring Your App

### View Logs
- Render Dashboard → Your Web Service → "Logs"
- Real-time log streaming
- Filter by severity

### Metrics
- Render Dashboard → Your Web Service → "Metrics"
- CPU, Memory, Request stats

### Health Checks
Render automatically monitors your app's health at `/`

## Automatic Deployments

Render automatically deploys when you push to GitHub:

```bash
git add .
git commit -m "Update application"
git push
```

Render will:
1. Detect the push
2. Build your application
3. Run tests (if configured)
4. Deploy automatically

## Custom Domain (Optional)

1. Go to your web service → "Settings"
2. Scroll to "Custom Domain"
3. Add your domain
4. Update DNS records as instructed

## Upgrading from Free Tier

Free tier limitations:
- Services spin down after 15 minutes of inactivity
- 750 hours/month of runtime
- 90 days of log retention

To upgrade:
- Render Dashboard → Billing
- Choose a paid plan for:
  - No spin down
  - More resources
  - Better performance

## Production Checklist

Before going live:

- [ ] Database initialized with migrations
- [ ] Supabase storage bucket created
- [ ] All environment variables set
- [ ] Default passwords changed
- [ ] Test all major features:
  - [ ] Login (admin & manager)
  - [ ] Stock allocation
  - [ ] Receipt upload
  - [ ] Receipt approval
  - [ ] Withdrawals
- [ ] Set up custom domain (optional)
- [ ] Configure monitoring/alerts

## Support Resources

- **Render Docs**: [render.com/docs](https://render.com/docs)
- **Render Community**: [community.render.com](https://community.render.com)
- **Project Docs**:
  - `QUICK_START.md` - Quick start guide
  - `SUPABASE_SETUP_GUIDE.md` - Supabase setup
  - `ARCHITECTURE.md` - System architecture

## Cost Estimate

**Free Tier:**
- Web Service: Free (with spin down)
- PostgreSQL: Free (90 days, then $7/month)
- Total: **$0/month** (first 90 days)

**Starter Tier:**
- Web Service: $7/month
- PostgreSQL: $7/month
- Total: **$14/month**

## Next Steps

1. ✅ Push code to GitHub (already done)
2. 🔄 Create Render account
3. 🔄 Deploy using Blueprint or Manual setup
4. 🔄 Initialize database
5. 🔄 Set up Supabase storage
6. 🔄 Test your application
7. 🔄 Change default passwords
8. 🚀 Go live!

---

**Ready to deploy?** Follow the steps above and your app will be live in minutes! 🎉
