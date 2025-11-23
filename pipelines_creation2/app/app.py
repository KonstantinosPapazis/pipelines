#!/usr/bin/env python3
"""
S3 Bucket Counter - ECS Scheduled Task
Counts the number of S3 buckets in the AWS account
"""
import os
import sys
import boto3
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def count_s3_buckets():
    """Count S3 buckets in the AWS account"""
    try:
        # Initialize S3 client
        s3_client = boto3.client('s3')
        
        # List all buckets
        response = s3_client.list_buckets()
        bucket_count = len(response.get('Buckets', []))
        
        # Get account ID for logging
        sts_client = boto3.client('sts')
        account_id = sts_client.get_caller_identity().get('Account', 'unknown')
        
        # Log results
        timestamp = datetime.utcnow().isoformat()
        print(f"[{timestamp}] Account: {account_id}")
        print(f"[{timestamp}] Total S3 buckets: {bucket_count}")
        
        # List bucket names (optional, can be disabled for large accounts)
        if os.getenv('LIST_BUCKET_NAMES', 'false').lower() == 'true':
            print(f"[{timestamp}] Bucket names:")
            for bucket in response.get('Buckets', []):
                print(f"  - {bucket['Name']} (created: {bucket['CreationDate']})")
        
        return bucket_count
        
    except Exception as e:
        print(f"ERROR: Failed to count S3 buckets: {str(e)}", file=sys.stderr)
        sys.exit(1)

if __name__ == '__main__':
    count_s3_buckets()

