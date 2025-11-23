import boto3
import os

def list_buckets():
    s3 = boto3.client('s3')
    response = s3.list_buckets()

    print("Existing buckets:")
    for bucket in response['Buckets']:
        print(f'  {bucket["Name"]}')

if __name__ == "__main__":
    # Ensure AWS credentials are available in the environment
    if not os.environ.get('AWS_ACCESS_KEY_ID') or not os.environ.get('AWS_SECRET_ACCESS_KEY'):
        print("Warning: AWS credentials not found in environment variables.")
    
    try:
        list_buckets()
    except Exception as e:
        print(f"Error listing buckets: {e}")
