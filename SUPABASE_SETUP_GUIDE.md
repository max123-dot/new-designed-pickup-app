# 🚀 Supabase Integration Guide

## ✅ Current Status

Your Flask application is **already configured** to use Supabase for:
- **Database**: PostgreSQL (via SQLAlchemy)
- **Storage**: Receipt image uploads (via HTTP API)

## 📋 Configuration Overview

### Environment Variables (`.env`)
```env
# Database Connection (Supabase PostgreSQL)
DB_USERNAME=postgres.abrvscbccrjzrwyhgwpd
DB_PASSWORD=ZOWlLroG9cuXt3oe
DB_HOST=aws-1-eu-west-1.pooler.supabase.com
DB_PORT=6543
DB_NAME=postgres

# Supabase Storage Configuration
SUPABASE_URL=https://abrvscbccrjzrwyhgwpd.supabase.co
SUPABASE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
SUPABASE_STORAGE_BUCKET=receipts
```

## 🗄️ Database Features

### Current Setup
- **ORM**: Flask-SQLAlchemy
- **Connection**: Supabase PostgreSQL via connection pooler
- **SSL**: Enabled (required for Supabase)

### Models in Use
1. **User** - Authentication and role management
2. **Center** - Pickup center locations
3. **Product** - Product catalog
4. **Inventory** - Stock management per center
5. **Receipt** - Transaction records with image proofs
6. **ProductPayout** - Payout rates per product/center
7. **Withdrawal** - Financial withdrawal records

### Database Operations
All database operations use SQLAlchemy ORM:
```python
# Example: Query centers
centers = Center.query.all()

# Example: Create new product
product = Product(name="Item", price=10.0)
db.session.add(product)
db.session.commit()

# Example: Filter receipts
receipts = Receipt.query.filter_by(status='pending').all()
```

## 📦 Storage Features

### Current Setup
- **Bucket**: `receipts`
- **Method**: Direct HTTP API (no SDK issues)
- **File Organization**: `center_{center_id}/{timestamp}_{filename}`

### Storage Operations

#### Upload Receipt Image
```python
from storage import upload_receipt_image

# In your route handler
if 'receipt_image' in request.files:
    file = request.files['receipt_image']
    proof_url = upload_receipt_image(file, center_id)
    # proof_url is the public URL to the uploaded image
```

#### Get Image URL
```python
from storage import get_receipt_image_url

public_url = get_receipt_image_url("center_1/20260215_123456_receipt.jpg")
```

#### Delete Image
```python
from storage import delete_receipt_image

delete_receipt_image("center_1/20260215_123456_receipt.jpg")
```

#### List Images for a Center
```python
from storage import list_receipt_images

images = list_receipt_images(center_id=1)
```

## 🔧 Required Supabase Configuration

### 1. Storage Bucket Setup
You need to ensure the `receipts` bucket exists in your Supabase project:

1. Go to: https://supabase.com/dashboard/project/abrvscbccrjzrwyhgwpd/storage/buckets
2. Create bucket named `receipts` if it doesn't exist
3. Set it as **Public** bucket (for public image URLs)

### 2. Storage Policies (RLS)
Add these policies to allow uploads:

```sql
-- Allow authenticated uploads
CREATE POLICY "Allow authenticated uploads"
ON storage.objects FOR INSERT
TO authenticated
WITH CHECK (bucket_id = 'receipts');

-- Allow public read access
CREATE POLICY "Allow public read access"
ON storage.objects FOR SELECT
TO public
USING (bucket_id = 'receipts');

-- Allow authenticated deletes
CREATE POLICY "Allow authenticated deletes"
ON storage.objects FOR DELETE
TO authenticated
USING (bucket_id = 'receipts');
```

### 3. Database Tables
Your database tables should already be created. If not, run:

```bash
python
>>> from app import app, db
>>> with app.app_context():
...     db.create_all()
...     print("Tables created!")
```

## 🧪 Testing Your Connection

### Test Database Connection
```bash
python test_db_connection.py
```

### Test Storage Connection
```bash
python test_storage_only.py
```

### Test Complete Setup
```bash
python test_complete_setup.py
```

## 🚀 Running Your Application

### Development
```bash
python app.py
```

### Production (Heroku/similar)
```bash
gunicorn app:app
```

## 📝 Common Operations

### Adding a New Model Field
1. Update the model in `models.py`
2. Create migration (if using Alembic) or recreate tables
3. Update relevant routes in `app.py`

### Changing Storage Bucket
1. Update `.env`: `SUPABASE_STORAGE_BUCKET=new_bucket_name`
2. Create the new bucket in Supabase dashboard
3. Set up storage policies for the new bucket

### Switching Supabase Projects
1. Update all credentials in `.env`
2. Recreate database tables
3. Recreate storage bucket and policies

## 🔐 Security Best Practices

1. **Never commit `.env`** - Already in `.gitignore`
2. **Use anon key for storage** - Already configured
3. **Enable RLS on tables** - Recommended for production
4. **Validate file uploads** - Max 16MB configured
5. **Use connection pooling** - Already configured (port 6543)

## 📚 File Structure

```
your-app/
├── app.py              # Main Flask application
├── config.py           # Configuration (loads from .env)
├── models.py           # SQLAlchemy models
├── storage.py          # Supabase Storage operations
├── logic.py            # Business logic
├── .env                # Environment variables (not in git)
├── .env.example        # Template for .env
└── requirements.txt    # Python dependencies
```

## 🆘 Troubleshooting

### Database Connection Issues
- Verify credentials in `.env`
- Check if Supabase project is active
- Ensure you're using the pooler connection (port 6543)

### Storage Upload Failures
- Verify `SUPABASE_URL` and `SUPABASE_KEY` are set
- Check if `receipts` bucket exists
- Verify storage policies are configured
- Check file size (max 16MB)

### Import Errors
```bash
pip install -r requirements.txt
```

## 🎯 Next Steps

1. ✅ Verify storage bucket exists
2. ✅ Set up storage policies
3. ✅ Test database connection
4. ✅ Test storage upload
5. ✅ Run the application

## 📞 Support Resources

- **Supabase Docs**: https://supabase.com/docs
- **Supabase Dashboard**: https://supabase.com/dashboard/project/abrvscbccrjzrwyhgwpd
- **Flask-SQLAlchemy**: https://flask-sqlalchemy.palletsprojects.com/
