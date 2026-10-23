"""
Supabase Storage Module
Handles image upload/download operations for receipt images using Supabase Storage.
Uses direct HTTP requests to avoid SDK compatibility issues.
"""

import os
import requests
from datetime import datetime
from werkzeug.utils import secure_filename
from config import Config

# Storage configuration
storage_config = {
    'url': None,
    'key': None,
    'bucket': None,
    'initialized': False
}

def init_storage(app):
    """Initialize Supabase storage with app config"""
    global storage_config
    
    supabase_url = app.config.get('SUPABASE_URL')
    supabase_key = app.config.get('SUPABASE_KEY')
    bucket_name = app.config.get('SUPABASE_STORAGE_BUCKET', 'receipts')
    
    if not supabase_url or not supabase_key:
        raise ValueError("SUPABASE_URL and SUPABASE_KEY must be set in environment variables")
    
    storage_config['url'] = supabase_url
    storage_config['key'] = supabase_key
    storage_config['bucket'] = bucket_name
    storage_config['initialized'] = True
    print(f"[OK] Supabase Storage initialized (HTTP): {supabase_url}")


def upload_receipt_image(file, center_id):
    """
    Upload a receipt image to Supabase Storage via HTTP
    
    Args:
        file: FileStorage object from Flask request
        center_id: ID of the center uploading the receipt
        
    Returns:
        str: Public URL of the uploaded image
        
    Raises:
        Exception: If upload fails
    """
    if not storage_config['initialized']:
        raise RuntimeError("Supabase storage not initialized. Call init_storage() first.")
    
    if not file:
        raise ValueError("No file provided")
    
    # Generate unique filename
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    original_filename = secure_filename(file.filename)
    filename = f"center_{center_id}/{timestamp}_{original_filename}"
    
    try:
        # Read file data
        file_data = file.read()
        file.seek(0)  # Reset file pointer for potential retries
        
        # Construct upload URL using correct Supabase API endpoint
        bucket = storage_config['bucket']
        base_url = storage_config['url'].rstrip('/')
        upload_url = f"{base_url}/storage/v1/object/{bucket}/{filename}"
        
        # Prepare headers with authorization
        headers = {
            'Authorization': f"Bearer {storage_config['key']}",
            'Content-Type': file.content_type or 'image/jpeg',
            'x-upsert': 'true'  # Allows overwriting existing files
        }
        
        # Upload file
        response = requests.post(upload_url, data=file_data, headers=headers)
        
        # Check for errors
        if response.status_code not in [200, 201]:
            error_msg = response.text
            try:
                error_json = response.json()
                error_msg = error_json.get('message', response.text)
            except:
                pass
            raise Exception(f"HTTP {response.status_code}: {error_msg}")
        
        # Construct public URL
        public_url = f"{base_url}/storage/v1/object/public/{bucket}/{filename}"
        
        print(f"✓ Uploaded receipt image: {filename}")
        return public_url
        
    except Exception as e:
        print(f"✗ Error uploading receipt image: {str(e)}")
        raise Exception(f"Failed to upload image: {str(e)}")


def get_receipt_image_url(filename):
    """
    Get the public URL for a receipt image
    
    Args:
        filename: Name/path of the file in storage
        
    Returns:
        str: Public URL of the image
    """
    if not storage_config['initialized']:
        raise RuntimeError("Supabase storage not initialized")
    
    bucket = storage_config['bucket']
    return f"{storage_config['url']}/storage/v1/object/public/{bucket}/{filename}"


def delete_receipt_image(filename):
    """
    Delete a receipt image from Supabase Storage via HTTP
    
    Args:
        filename: Name/path of the file to delete
        
    Returns:
        bool: True if successful
        
    Raises:
        Exception: If deletion fails
    """
    if not storage_config['initialized']:
        raise RuntimeError("Supabase storage not initialized")
    
    try:
        bucket = storage_config['bucket']
        delete_url = f"{storage_config['url']}/storage/v1/object/{bucket}/{filename}"
        
        headers = {
            'Authorization': f"Bearer {storage_config['key']}"
        }
        
        response = requests.delete(delete_url, headers=headers)
        
        if response.status_code not in [200, 204]:
            raise Exception(f"HTTP {response.status_code}: {response.text}")
        
        print(f"✓ Deleted receipt image: {filename}")
        return True
        
    except Exception as e:
        print(f"✗ Error deleting receipt image: {str(e)}")
        raise Exception(f"Failed to delete image: {str(e)}")


def list_receipt_images(center_id):
    """
    List all receipt images for a specific center
    
    Args:
        center_id: ID of the center
        
    Returns:
        list: List of file objects
    """
    if not storage_config['initialized']:
        raise RuntimeError("Supabase storage not initialized")
    
    try:
        bucket = storage_config['bucket']
        path = f"center_{center_id}/"
        
        # Construct list URL with prefix parameter
        list_url = f"{storage_config['url']}/storage/v1/object/list/{bucket}"
        
        headers = {
            'Authorization': f"Bearer {storage_config['key']}",
            'Content-Type': 'application/json'
        }
        
        data = {"prefix": path}
        
        response = requests.post(list_url, json=data, headers=headers)
        
        if response.status_code not in [200, 201]:
            raise Exception(f"HTTP {response.status_code}: {response.text}")
        
        files = response.json().get('objects', [])
        return files
        
    except Exception as e:
        print(f"✗ Error listing receipt images: {str(e)}")
        return []
