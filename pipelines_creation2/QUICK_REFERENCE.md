# Platform Engineering Quick Reference

## Installation

```bash
# Install platform CLI
pip install -e .

# Verify installation
platform --help
```

## Common Commands

### Initialize Application

```bash
# Create new application
platform init my-app

# Create specific type
platform init my-app --type ecs-scheduled-task
```

### Validate Configuration

```bash
# Validate current directory
platform validate

# Validate specific directory
platform validate --app-dir /path/to/app
```

### Build Docker Image

```bash
# Build locally
platform build

# Build and push to registry
platform build --push
```

### Package Application

```bash
# Package with version from config
platform package

# Package with specific version
platform package --version 1.2.3

# Package to specific directory
platform package --output-dir ./dist
```

### Generate Task Definition

```bash
# Generate with default template repo
platform generate-task-def

# Specify template repository
platform generate-task-def \
  --template-repo https://bitbucket.company.com/templates/ecs-templates.git \
  --template-version v1.2.0
```

### Check Status

```bash
# Show application status
platform status
```

## Application Structure

```
my-app/
├── app-config.yaml      # Required: Application configuration
├── Dockerfile           # Required: Docker build definition
├── app.py              # Application entry point
├── requirements.txt    # Python dependencies
├── src/                # Source code directory
│   └── __init__.py
└── README.md          # Documentation
```

## Configuration Example

```yaml
# app-config.yaml
metadata:
  name: my-app
  version: "1.0.0"
  description: "My application"

application:
  resources:
    cpu: 256      # CPU units (256 = 0.25 vCPU)
    memory: 512   # Memory in MB
  
  env:
    - name: LOG_LEVEL
      value: "INFO"

schedule:
  enabled: true
  schedule_expression: "cron(0 2 ? * SUN *)"
```

## Workflow

```bash
# 1. Initialize
platform init my-app
cd my-app

# 2. Develop
vim app.py
vim app-config.yaml

# 3. Validate
platform validate

# 4. Build
platform build

# 5. Package
platform package

# 6. Commit and push
git add .
git commit -m "Initial version"
git push
```

## Troubleshooting

### Validation Errors

```bash
# Check specific errors
platform validate

# Common issues:
# - Missing required fields in app-config.yaml
# - Invalid resource values
# - Missing Dockerfile
```

### Build Errors

```bash
# Test Dockerfile manually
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

## Environment Variables

```bash
# Template repository
export TEMPLATE_REPO_URL=https://bitbucket.company.com/templates/ecs-templates.git
export TEMPLATE_VERSION=v1.2.0

# Image registry
export IMAGE_REGISTRY=nexus.company.com
```

## CI/CD Integration

```yaml
# Example GitHub Actions
- name: Validate
  run: platform validate

- name: Build
  run: platform build --push

- name: Package
  run: platform package

- name: Generate Task Definition
  run: |
    platform generate-task-def \
      --template-repo ${{ secrets.TEMPLATE_REPO_URL }} \
      --template-version ${{ secrets.TEMPLATE_VERSION }}
```

## Best Practices

1. ✅ Always validate before committing
2. ✅ Use semantic versioning
3. ✅ Start with minimal resources
4. ✅ Document environment variables
5. ✅ Keep Dockerfile optimized
6. ✅ Test locally before packaging

## Resources

- **PLATFORM_GUIDE.md**: Detailed guide
- **PLATFORM_ENGINEERING.md**: Architecture overview
- **CENTRALIZED_TEMPLATES.md**: Template repository guide
- **OCTOPUS_INTEGRATION.md**: Deployment guide

