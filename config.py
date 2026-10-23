import os
from datetime import timedelta
from urllib.parse import quote_plus
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    
    # Database Configuration - Support both DATABASE_URL and individual variables
    # DATABASE_URL is used by Render and other hosting platforms
    DATABASE_URL = os.environ.get('DATABASE_URL')
    
    if DATABASE_URL:
        # Use DATABASE_URL if provided (production/Render)
        # Parse and fix potential issues with special characters in password
        from urllib.parse import urlparse, urlunparse
        
        try:
            parsed = urlparse(DATABASE_URL)
            
            # If password contains special chars, it should already be encoded
            # But ensure SSL mode is set for Supabase connections
            if 'sslmode' not in DATABASE_URL:
                # Add sslmode parameter
                if parsed.query:
                    new_query = f"{parsed.query}&sslmode=require"
                else:
                    new_query = "sslmode=require"
                
                # Reconstruct URL with SSL mode
                parsed = parsed._replace(query=new_query)
                SQLALCHEMY_DATABASE_URI = urlunparse(parsed)
            else:
                SQLALCHEMY_DATABASE_URI = DATABASE_URL
                
            print(f"[OK] Using DATABASE_URL for database connection")
        except Exception as e:
            print(f"[ERROR] Failed to parse DATABASE_URL: {e}")
            raise ValueError(f"Invalid DATABASE_URL format: {e}")
    else:
        # Fall back to individual variables (local development)
        DB_USERNAME = os.environ.get('DB_USERNAME')
        DB_PASSWORD = os.environ.get('DB_PASSWORD')
        DB_HOST = os.environ.get('DB_HOST')
        DB_PORT = os.environ.get('DB_PORT', '5432')
        DB_NAME = os.environ.get('DB_NAME')
        
        # Validate required database credentials
        if not all([DB_USERNAME, DB_PASSWORD, DB_HOST, DB_NAME]):
            raise ValueError(
                "❌ Missing required database credentials!\n"
                "Please set either DATABASE_URL or the following in your .env file:\n"
                "  - DB_USERNAME\n"
                "  - DB_PASSWORD\n"
                "  - DB_HOST\n"
                "  - DB_NAME\n"
                "See .env.example for reference."
            )
        
        # URL-encode password to handle special characters
        encoded_password = quote_plus(DB_PASSWORD)
        
        # Construct database URI with SSL mode for Supabase
        SQLALCHEMY_DATABASE_URI = (
            f"postgresql://{DB_USERNAME}:{encoded_password}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
            f"?sslmode=require"
        )
        print(f"[OK] Configured to connect to Supabase PostgreSQL at {DB_HOST}")
    
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_pre_ping': True,  # Verify connections before using
        'pool_recycle': 300,    # Recycle connections after 5 minutes
    }
    PERMANENT_SESSION_LIFETIME = timedelta(hours=24)
    
    # Supabase Storage config for receipt images
    SUPABASE_URL = os.environ.get('SUPABASE_URL')
    SUPABASE_KEY = os.environ.get('SUPABASE_KEY')
    SUPABASE_STORAGE_BUCKET = os.environ.get('SUPABASE_STORAGE_BUCKET', 'receipts')
    
    # App config
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size

