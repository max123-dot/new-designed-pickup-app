# 🏗️ Supabase Architecture Overview

## System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    FLASK WEB APPLICATION                     │
│                                                              │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │ app.py   │  │models.py │  │storage.py│  │config.py │   │
│  │          │  │          │  │          │  │          │   │
│  │ Routes & │  │SQLAlchemy│  │ Storage  │  │   .env   │   │
│  │ Business │  │  Models  │  │   API    │  │  Loader  │   │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘   │
│       │              │              │             │         │
└───────┼──────────────┼──────────────┼─────────────┼─────────┘
        │              │              │             │
        └──────────────┴──────────────┴─────────────┘
                       │              │
        ┌──────────────┘              └──────────────┐
        │                                            │
        │ SQLAlchemy + psycopg2                      │ HTTP REST API
        │ Port: 6543 (Pooler)                        │ Authorization: Bearer
        │ SSL: Required                              │ Content-Type: multipart
        │                                            │
        ▼                                            ▼
┌─────────────────────────────────────────────────────────────┐
│                      SUPABASE CLOUD                          │
│                                                              │
│  ┌──────────────────────────┐  ┌──────────────────────────┐│
│  │   PostgreSQL Database    │  │    Storage Buckets       ││
│  │                          │  │                          ││
│  │  Tables:                 │  │  📦 receipts/            ││
│  │  • users                 │  │     ├── center_1/        ││
│  │  • centers               │  │     │   └── images...    ││
│  │  • products              │  │     ├── center_2/        ││
│  │  • inventory             │  │     │   └── images...    ││
│  │  • receipts              │  │     └── center_3/        ││
│  │  • product_payouts       │  │         └── images...    ││
│  │  • withdrawals           │  │                          ││
│  │                          │  │  Public URLs enabled     ││
│  └──────────────────────────┘  └──────────────────────────┘│
│                                                              │
│  Region: EU West 1 (Ireland)                                │
│  Project: abrvscbccrjzrwyhgwpd                              │
└─────────────────────────────────────────────────────────────┘
```

## Data Flow

### 📝 Receipt Upload Flow
```
1. Manager uploads receipt via web form
   ↓
2. Flask receives file + form data
   ↓
3. storage.py uploads image to Supabase Storage
   ↓
4. Supabase returns public URL
   ↓
5. Receipt record saved to database with image URL
   ↓
6. Success response to user
```

### 🔍 Receipt Review Flow
```
1. Admin views pending receipts
   ↓
2. Flask queries database for receipts
   ↓
3. Template displays receipt details + image URL
   ↓
4. Admin approves/rejects
   ↓
5. Stock deducted & payout calculated
   ↓
6. Database updated
```

## Connection Details

### Database Connection
```
Protocol:  PostgreSQL
Host:      aws-1-eu-west-1.pooler.supabase.com
Port:      6543 (Connection Pooler)
Database:  postgres
SSL:       Required
ORM:       SQLAlchemy 3.1.1
Driver:    psycopg2-binary 2.9.9
```

### Storage Connection
```
Protocol:  HTTPS REST API
Endpoint:  https://bsfdmaqicjjkaqpzeppi.supabase.co/storage/v1
Auth:      Bearer token (anon key)
Bucket:    receipts (public)
Method:    Direct HTTP (requests library)
```

## Security Features

### Database
- ✅ SSL/TLS encryption in transit
- ✅ Connection pooling (prevents exhaustion)
- ✅ Password URL encoding (special chars safe)
- ✅ Auto-reconnect on connection loss
- ⚠️  RLS (Row Level Security) - Recommended to enable

### Storage
- ✅ HTTPS only
- ✅ Bearer token authentication
- ✅ File size limits (16MB max)
- ✅ Secure filename generation
- ✅ Organized folder structure
- ⚠️  Storage policies - Must be configured

## Environment Variables

```env
# Database (PostgreSQL)
DB_USERNAME=postgres.bsfdmaqicjjkaqpzeppi
DB_PASSWORD=***
DB_HOST=aws-1-eu-west-1.pooler.supabase.com
DB_PORT=6543
DB_NAME=postgres

# Storage
SUPABASE_URL=https://bsfdmaqicjjkaqpzeppi.supabase.co
SUPABASE_KEY=eyJhbGci...
SUPABASE_STORAGE_BUCKET=receipts

# App
SECRET_KEY=***
```

## Performance Optimizations

### Database
- **Connection Pooling**: Reuses connections (port 6543)
- **Pool Pre-Ping**: Validates connections before use
- **Pool Recycle**: Refreshes connections every 5 minutes
- **Lazy Loading**: SQLAlchemy loads data on-demand

### Storage
- **Direct HTTP**: No SDK overhead
- **Streaming Uploads**: Efficient for large files
- **CDN-backed**: Fast global access to images
- **Public URLs**: No auth needed for image display

## Scalability

### Current Setup
- ✅ Handles multiple concurrent users
- ✅ Connection pooling prevents bottlenecks
- ✅ Stateless design (easy to scale horizontally)
- ✅ CDN for static assets (images)

### Future Considerations
- Add Redis for session management
- Implement database read replicas
- Add image compression before upload
- Enable RLS for multi-tenant security
- Add background job queue (Celery)

## Monitoring & Debugging

### Database Queries
```python
# Enable SQL logging
app.config['SQLALCHEMY_ECHO'] = True
```

### Storage Operations
```python
# Logs are printed to console
# Look for: ✓ Uploaded receipt image: ...
#          ✗ Error uploading receipt image: ...
```

### Health Checks
```bash
# Quick check
python quick_check.py

# Full verification
python verify_supabase.py

# Test specific endpoint
python test_db_connection.py
python test_storage_only.py
```

## Backup & Recovery

### Database
- Supabase provides automatic daily backups
- Point-in-time recovery available
- Manual backups via `pg_dump`

### Storage
- Files are replicated across availability zones
- Manual backup: Download all files via API
- Versioning: Not enabled by default

## Cost Optimization

### Free Tier Limits
- Database: 500MB storage
- Storage: 1GB files
- Bandwidth: 2GB/month
- API requests: Unlimited

### Tips
- Compress images before upload
- Delete old receipts periodically
- Use connection pooling (already configured)
- Monitor usage in Supabase dashboard

## Support & Resources

- **Dashboard**: https://supabase.com/dashboard/project/bsfdmaqicjjkaqpzeppi
- **Docs**: https://supabase.com/docs
- **Status**: https://status.supabase.com
- **Community**: https://github.com/supabase/supabase/discussions
