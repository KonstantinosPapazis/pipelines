# Modern CI/CD Pipeline System for ECS Applications

A Helm-like templating system for deploying containerized applications to AWS ECS, replacing traditional Jenkins/Octopus workflows with a modern, developer-friendly approach.

## Overview

This pipeline system provides:

- **Developer Control**: Developers define their application requirements in `app-config.yaml`
- **System Separation**: Infrastructure and system configuration is managed separately
- **Helm-like Templating**: Template-based generation of ECS task definitions and EventBridge rules
- **Modern CI/CD**: GitHub Actions (can be adapted to GitLab CI, Bitbucket Pipelines, etc.)
- **Docker Best Practices**: Multi-stage builds, proper Dockerfiles, no hidden abstractions

## Architecture

```
┌─────────────────────┐
│ Template Repository │
│ (Centralized)       │
│ - task-definition   │
│   .yaml.tpl         │
│ - Versioned         │
└──────────┬──────────┘
           │
           │ Git Clone
           │ (during CI/CD)
           ▼
┌─────────────────────┐
│  App Repository     │
│  (Developer)        │
│                     │
│  - app.py           │
│  - Dockerfile       │
│  - app-config.yaml  │
└──────────┬──────────┘
           │
           │ CI/CD Pipeline
           │
           ▼
┌─────────────────────┐
│ Template Engine     │
│                     │
│  Combines:          │
│  - Templates (repo) │
│  - app-config       │
│  - system-config    │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│ Generated Files     │
│                     │
│  - Task Def JSON    │
│  - Octopus Format   │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│  Octopus Deploy     │
│                     │
│  - Task Definition  │
│  - Environment Vars │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│  AWS ECS            │
│                     │
│  - Task             │
│  - Scheduled Task   │
└─────────────────────┘
```

## Directory Structure

### Application Repository

```
.
├── app/                          # Application code
│   ├── Dockerfile               # Docker build definition
│   ├── requirements.txt         # Python dependencies
│   ├── app.py                   # Main application code
│   ├── app-config.yaml          # Developer-defined config
│   └── src/                     # Source code
│
├── pipeline/                     # Pipeline utilities
│   ├── template-engine.py       # Template rendering engine
│   ├── octopus-integration.py   # Octopus integration helper
│   └── requirements.txt
│
├── .github/workflows/            # CI/CD pipeline
│   └── ci-cd.yml
│
└── bitbucket-pipelines.yml       # Bitbucket CI/CD
```

### Template Repository (Centralized)

```
template-repo/
├── templates/
│   └── ecs/
│       ├── task-definition.yaml.tpl
│       └── eventbridge-rule.yaml.tpl
├── README.md
└── .gitignore
```

**Note**: Templates are hosted in a separate, centralized repository that applications reference during CI/CD.

## Quick Start

### 1. Define Your Application

Create `app/app-config.yaml`:

```yaml
metadata:
  name: my-app
  version: "1.0.0"

application:
  resources:
    cpu: 256
    memory: 512
  env:
    - name: MY_VAR
      value: "my-value"

schedule:
  enabled: true
  schedule_expression: "cron(0 2 ? * SUN *)"
```

### 2. Build and Test Locally

```bash
# Build Docker image
cd app
docker build -t my-app:test .

# Test template generation (with centralized templates)
cd ..
pip install -r pipeline/requirements.txt
python pipeline/template-engine.py \
  --app-config app/app-config.yaml \
  --template-repo https://bitbucket.company.com/templates/ecs-templates.git \
  --template-version v1.2.0 \
  --output-dir generated/test \
  --octopus-format
```

### 3. Configure CI/CD

Set up GitHub Secrets (or equivalent in your CI system):

**Template Repository**:
- `TEMPLATE_REPO_URL`: Git URL for template repository (e.g., `https://bitbucket.company.com/templates/ecs-templates.git`)
- `TEMPLATE_VERSION`: Template version to use (e.g., `v1.2.0` or `main`)

**Container Registry**:
- `NEXUS_USERNAME` / `NEXUS_PASSWORD`: Container registry credentials

**AWS Configuration**:
- `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY`: AWS credentials
- `CLUSTER_ARN`: ECS cluster ARN
- `EXECUTION_ROLE_ARN`: ECS task execution role
- `TASK_ROLE_ARN`: ECS task role
- `EVENTBRIDGE_ROLE_ARN`: EventBridge execution role
- `SUBNETS`: Comma-separated subnet IDs
- `SECURITY_GROUPS`: Comma-separated security group IDs

**Octopus Deploy** (optional):
- `OCTOPUS_SERVER`: Octopus server URL
- `OCTOPUS_API_KEY`: Octopus API key

### 4. Deploy

Push to `main` branch for production deployment, or `develop` for dev.

## How It Works

### Developer Workflow

1. **Write Application Code**: Create your Python/Node/Go/etc. application
2. **Define Dockerfile**: Standard Dockerfile with no hidden abstractions
3. **Configure App**: Edit `app-config.yaml` with:
   - Resource requirements (CPU, memory)
   - Environment variables
   - Scheduling requirements
   - Health checks
4. **Commit and Push**: CI/CD pipeline handles the rest

### System Workflow

1. **Build**: Docker image is built and pushed to Nexus
2. **Template Generation**: Template engine combines:
   - `app-config.yaml` (developer-defined)
   - System configuration (from CI/CD env vars/secrets)
3. **Deploy**: Generated task definitions are registered with ECS
4. **Schedule**: EventBridge rules are created for scheduled tasks

### Template Engine

The template engine (`pipeline/template-engine.py`) uses Jinja2 templates to:

- Merge developer config with system defaults
- Generate ECS task definitions in JSON format
- Create EventBridge rules for scheduled tasks
- Inject system environment variables
- Apply IAM roles and network configuration

## Configuration

### Application Configuration (`app-config.yaml`)

Developers define:

- **Metadata**: Name, version, description
- **Resources**: CPU and memory requirements
- **Environment Variables**: App-specific env vars
- **Scheduling**: Cron expressions for scheduled tasks
- **Health Checks**: Optional health check configuration
- **Logging**: Log driver configuration

### System Configuration

System configuration comes from:

1. **CI/CD Environment Variables**: Set during pipeline execution
2. **Secrets Management**: AWS Secrets Manager, HashiCorp Vault, etc.
3. **Terraform Outputs**: Infrastructure repository provides:
   - Cluster ARN
   - Subnet IDs
   - Security Group IDs
   - IAM Role ARNs

See `system-config.example.yaml` for reference.

## Adapting to Your CI/CD System

### Bitbucket Pipelines

Create `bitbucket-pipelines.yml`:

```yaml
image: atlassian/default-image:latest

pipelines:
  default:
    - step:
        name: Build and Deploy
        script:
          - docker build -t $IMAGE_NAME:$IMAGE_TAG ./app
          - docker push $IMAGE_NAME:$IMAGE_TAG
          - python pipeline/template-engine.py --app-config app/app-config.yaml
          - aws ecs register-task-definition --cli-input-json file://generated/task-definition.json
```

### GitLab CI

Create `.gitlab-ci.yml`:

```yaml
stages:
  - build
  - deploy

build:
  stage: build
  script:
    - docker build -t $CI_REGISTRY_IMAGE:$CI_COMMIT_SHORT_SHA ./app
    - docker push $CI_REGISTRY_IMAGE:$CI_COMMIT_SHORT_SHA

deploy:
  stage: deploy
  script:
    - python pipeline/template-engine.py --app-config app/app-config.yaml
    - aws ecs register-task-definition --cli-input-json file://generated/task-definition.json
```

### Jenkins (without Amici/Dagger)

Create `Jenkinsfile`:

```groovy
pipeline {
    agent any
    
    stages {
        stage('Build') {
            steps {
                sh 'docker build -t ${IMAGE_NAME}:${BUILD_NUMBER} ./app'
                sh 'docker push ${IMAGE_NAME}:${BUILD_NUMBER}'
            }
        }
        
        stage('Generate Manifests') {
            steps {
                sh 'pip install -r pipeline/requirements.txt'
                sh 'python pipeline/template-engine.py --app-config app/app-config.yaml'
            }
        }
        
        stage('Deploy') {
            steps {
                sh 'aws ecs register-task-definition --cli-input-json file://generated/task-definition.json'
            }
        }
    }
}
```

## Example: S3 Bucket Counter

The included example (`app/app.py`) demonstrates:

- A Python application that counts S3 buckets
- Scheduled execution (weekly)
- Proper error handling and logging
- Environment variable configuration

## Benefits Over Previous Approach

1. **Transparency**: No hidden abstractions (Amici/Dagger)
2. **Control**: Developers own their Dockerfiles
3. **Flexibility**: Easy to customize build process
4. **Separation**: Clear boundary between app and system config
5. **Standardization**: Helm-like templating familiar to Kubernetes users
6. **Version Control**: All configuration in Git
7. **Testing**: Can test template generation locally

## Migration Path

1. **Phase 1**: Set up new pipeline alongside existing one
2. **Phase 2**: Migrate one application as proof of concept
3. **Phase 3**: Gradually migrate other applications
4. **Phase 4**: Decommission old Jenkins/Octopus setup

## Troubleshooting

### Template Generation Fails

- Check that `app-config.yaml` is valid YAML
- Verify all required fields are present
- Check template syntax in `templates/` directory

### Deployment Fails

- Verify AWS credentials have necessary permissions
- Check that IAM roles exist and are correct
- Ensure subnet IDs and security groups are valid
- Verify cluster ARN is correct

### Scheduled Task Not Running

- Check EventBridge rule is created and enabled
- Verify cron expression is valid
- Check CloudWatch Logs for task execution errors
- Ensure task role has necessary permissions

## Contributing

When adding new features:

1. Update templates in `templates/`
2. Extend `app-config.yaml` schema
3. Update template engine if needed
4. Add tests and documentation

## License

[Your License Here]

