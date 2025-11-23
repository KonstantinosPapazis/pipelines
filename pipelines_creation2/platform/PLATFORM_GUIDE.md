# Platform Engineering Guide

## Overview

This platform engineering solution provides self-service tools for developers to package and deploy applications without deep infrastructure knowledge.

## Philosophy

- **Self-Service**: Developers can package and deploy independently
- **Standardization**: Consistent structure and configuration
- **Transparency**: No hidden abstractions, explicit Dockerfiles
- **Validation**: Built-in validation ensures quality
- **Packaging**: Standardized package format for deployment

## Platform CLI

The `platform` CLI tool provides a simple interface for developers:

```bash
# Initialize new application
platform init my-app

# Validate configuration
platform validate

# Build Docker image
platform build

# Package application
platform package

# Generate task definition
platform generate-task-def

# Show status
platform status
```

## Application Structure

All applications follow a standard structure:

```
my-app/
├── app-config.yaml      # Application configuration
├── Dockerfile           # Docker build definition
├── app.py              # Application entry point
├── requirements.txt    # Python dependencies
├── src/                # Source code
│   └── __init__.py
└── README.md           # Application documentation
```

## Application Configuration

The `app-config.yaml` file defines application requirements:

```yaml
metadata:
  name: my-app
  version: "1.0.0"
  description: "My application"

application:
  resources:
    cpu: 256      # CPU units
    memory: 512   # Memory in MB
  
  env:
    - name: LOG_LEVEL
      value: "INFO"

schedule:
  enabled: true
  schedule_expression: "cron(0 2 ? * SUN *)"
```

## Packaging

Applications are packaged into standardized artifacts:

```
packages/
└── my-app-1.0.0.tar.gz
    ├── app-config.yaml
    ├── Dockerfile
    ├── src/
    ├── metadata.json
    └── ...
```

Package includes:
- Application code
- Configuration files
- Dockerfile
- Metadata (version, resources, etc.)
- Checksums for verification

## Validation

The platform validates:

- ✅ Required files present
- ✅ Configuration syntax
- ✅ Resource requirements (CPU/Memory)
- ✅ Dockerfile best practices
- ✅ Schedule expressions
- ⚠️  Warnings for potential issues

## Deployment Flow

```
1. Developer: platform init my-app
   ↓
2. Developer: Edit app-config.yaml, write code
   ↓
3. Developer: platform validate
   ↓
4. Developer: platform package
   ↓
5. CI/CD Pipeline:
   - Builds Docker image
   - Generates task definition from templates
   - Uploads to Octopus
   ↓
6. Octopus: Deploys to ECS
```

## Platform Standards

### Resource Requirements

- **CPU**: Must be in 256 CPU unit increments (0.25 vCPU)
- **Memory**: Minimum 512 MB
- **CPU:Memory**: Must match valid Fargate combinations

### Dockerfile Standards

- Multi-stage builds for optimization
- Non-root user execution
- Proper layer caching
- Security best practices

### Configuration Standards

- Semantic versioning (x.y.z)
- Valid cron expressions for scheduling
- Required IAM permissions documented
- Environment variables defined

## Developer Workflow

### 1. Initialize Application

```bash
platform init my-app --type ecs-scheduled-task
cd my-app
```

### 2. Develop Application

```bash
# Edit app.py, add dependencies to requirements.txt
vim app.py
vim requirements.txt

# Test locally
python app.py
```

### 3. Configure Application

```bash
# Edit app-config.yaml
vim app-config.yaml

# Set resources, environment variables, schedule
```

### 4. Validate

```bash
platform validate
```

### 5. Build and Package

```bash
# Build Docker image
platform build

# Package application
platform package
```

### 6. Deploy

```bash
# Commit and push
git add .
git commit -m "Initial version"
git push

# CI/CD pipeline handles deployment
```

## Platform Benefits

### For Developers

- ✅ Simple CLI interface
- ✅ Standardized structure
- ✅ Built-in validation
- ✅ Clear documentation
- ✅ Fast onboarding

### For Platform Team

- ✅ Consistent deployments
- ✅ Standardized packages
- ✅ Easy to maintain templates
- ✅ Centralized configuration
- ✅ Quality gates

### For Organization

- ✅ Faster time to production
- ✅ Reduced errors
- ✅ Better compliance
- ✅ Easier auditing
- ✅ Scalable process

## Integration with CI/CD

The platform integrates seamlessly with CI/CD:

```yaml
# CI/CD Pipeline
- name: Validate Application
  run: platform validate

- name: Build Image
  run: platform build --push

- name: Package Application
  run: platform package

- name: Generate Task Definition
  run: platform generate-task-def
```

## Customization

### Application Types

Supported types:
- `ecs-scheduled-task`: ECS scheduled tasks
- `ecs-service`: ECS services (coming soon)
- `lambda`: AWS Lambda (coming soon)

### Templates

Templates are versioned and centralized:
- Fetch from template repository
- Pin to specific versions
- Easy to update

## Best Practices

1. **Version Control**: Always use semantic versioning
2. **Validation**: Run `platform validate` before committing
3. **Resources**: Start small, scale as needed
4. **Security**: Follow Dockerfile best practices
5. **Documentation**: Keep README updated

## Troubleshooting

### Validation Fails

```bash
# Check specific errors
platform validate

# Fix errors in app-config.yaml
vim app-config.yaml
```

### Build Fails

```bash
# Check Dockerfile syntax
docker build -t test .

# Check for missing files
ls -la
```

### Package Issues

```bash
# Verify package contents
tar -tzf packages/my-app-1.0.0.tar.gz

# Check metadata
tar -xzf packages/my-app-1.0.0.tar.gz
cat my-app-1.0.0/metadata.json
```

## Next Steps

1. Install platform CLI
2. Initialize your first application
3. Follow the developer workflow
4. Deploy via CI/CD

## Support

For platform engineering questions:
- Check documentation
- Review examples
- Contact platform team

