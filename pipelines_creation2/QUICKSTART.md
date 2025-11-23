# Quick Start Guide

Get up and running with the new pipeline system in 5 minutes.

## Prerequisites

- Python 3.11+
- Docker
- AWS CLI configured (for deployment)
- Git

## Step 1: Install Dependencies

```bash
make install
# or manually:
pip install -r pipeline/requirements.txt
pip install -r app/requirements.txt
```

## Step 2: Validate Configuration

```bash
make validate
```

This checks:
- `app-config.yaml` syntax
- Template syntax

## Step 3: Build Docker Image

```bash
make build
# or manually:
docker build -t s3-bucket-counter:latest ./app
```

## Step 4: Generate Task Definitions

```bash
# Set environment variables (or use defaults)
export ENVIRONMENT=dev
export AWS_REGION=us-east-1
export CLUSTER_ARN=arn:aws:ecs:us-east-1:123456789012:cluster/my-cluster
export EXECUTION_ROLE_ARN=arn:aws:iam::123456789012:role/ecsTaskExecutionRole
export TASK_ROLE_ARN=arn:aws:iam::123456789012:role/ecsTaskRole
export EVENTBRIDGE_ROLE_ARN=arn:aws:iam::123456789012:role/ecsEventsRole
export SUBNETS=subnet-12345678,subnet-87654321
export SECURITY_GROUPS=sg-12345678
export IMAGE_REGISTRY=nexus.company.com
export IMAGE_TAG=latest

# Generate
make generate ENVIRONMENT=dev
```

Or use the Makefile shortcut:

```bash
make generate
```

## Step 5: Review Generated Files

```bash
ls -la generated/dev/
cat generated/dev/s3-bucket-counter-task-definition.json
```

## Step 6: Deploy (Optional)

```bash
# Review deployment commands
make deploy-local ENVIRONMENT=dev

# Actually deploy (requires AWS credentials)
APP_NAME=s3-bucket-counter
aws ecs register-task-definition \
  --cli-input-json file://generated/dev/${APP_NAME}-task-definition.json
```

## Step 7: Test Locally

```bash
# Run the application locally
make run-local

# Or run in Docker
make docker-run
```

## Common Commands

```bash
make help              # Show all available commands
make build             # Build Docker image
make generate          # Generate ECS manifests
make validate          # Validate configuration
make clean             # Clean generated files
make all               # Run everything
```

## Next Steps

1. **Customize Your App**: Edit `app/app-config.yaml` for your application
2. **Set Up CI/CD**: Configure GitHub Actions, GitLab CI, or Bitbucket Pipelines
3. **Configure Secrets**: Set up CI/CD secrets for your environment
4. **Deploy**: Push to your repository and watch the pipeline run

## Troubleshooting

### Template Generation Fails

```bash
# Check Python dependencies
pip install -r pipeline/requirements.txt

# Validate YAML
python -c "import yaml; yaml.safe_load(open('app/app-config.yaml'))"
```

### Docker Build Fails

```bash
# Check Dockerfile syntax
docker build -t test ./app

# Check for missing files
ls -la app/
```

### AWS Deployment Fails

```bash
# Verify AWS credentials
aws sts get-caller-identity

# Check IAM permissions
aws iam get-role --role-name ecsTaskExecutionRole
```

## Example: Customizing for Your App

1. **Change app name** in `app/app-config.yaml`:
   ```yaml
   metadata:
     name: my-awesome-app
   ```

2. **Adjust resources**:
   ```yaml
   application:
     resources:
       cpu: 512      # 0.5 vCPU
       memory: 1024  # 1 GB
   ```

3. **Add environment variables**:
   ```yaml
   application:
     env:
       - name: DATABASE_URL
         value: "${DATABASE_URL}"
       - name: API_KEY
         value: "${API_KEY}"
   ```

4. **Update scheduling**:
   ```yaml
   schedule:
     enabled: true
     schedule_expression: "cron(0 9 * * MON-FRI *)"  # Weekdays at 9 AM
   ```

5. **Regenerate**:
   ```bash
   make generate
   ```

## CI/CD Integration

### GitHub Actions

Already configured in `.github/workflows/ci-cd.yml`. Just:
1. Set up repository secrets
2. Push to repository

### Bitbucket Pipelines

Already configured in `bitbucket-pipelines.yml`. Just:
1. Configure repository variables
2. Push to repository

### GitLab CI

Create `.gitlab-ci.yml` (see README.md for example)

### Jenkins

Create `Jenkinsfile` (see README.md for example)

## Getting Help

- Check `README.md` for detailed documentation
- Review `MIGRATION_GUIDE.md` for migration from old system
- See `app/app-config.yaml` for configuration examples
- Check `templates/` for template customization

