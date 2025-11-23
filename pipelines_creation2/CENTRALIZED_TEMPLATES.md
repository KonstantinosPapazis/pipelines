# Centralized Template Repository Architecture

## Overview

This document describes the centralized template repository approach where all ECS task definition templates are hosted in a single repository, and application repositories fetch templates during CI/CD.

## Architecture

```
┌─────────────────────┐
│ Template Repository │
│ (Centralized)       │
│                     │
│ - task-definition   │
│   .yaml.tpl         │
│ - eventbridge-rule  │
│   .yaml.tpl         │
│ - Versioned with    │
│   Git tags          │
└──────────┬──────────┘
           │
           │ Git Clone
           │ (during CI/CD)
           ▼
┌─────────────────────┐
│ Application Repo    │
│                     │
│ - app-config.yaml   │
│ - Dockerfile        │
│ - CI/CD Pipeline    │
└──────────┬──────────┘
           │
           │ Generate
           ▼
┌─────────────────────┐
│ Task Definition     │
│ JSON                │
│                     │
│ - Combined config   │
│ - Ready for Octopus │
└─────────────────────┘
```

## Template Repository Structure

```
template-repo/
├── templates/
│   └── ecs/
│       ├── task-definition.yaml.tpl
│       └── eventbridge-rule.yaml.tpl
├── README.md
└── .gitignore
```

## Benefits

1. **Single Source of Truth**: All templates in one place
2. **Version Control**: Git tags for template versions
3. **Consistency**: All apps use same template structure
4. **Easy Updates**: Update once, all apps benefit
5. **Separation**: Templates separate from application code

## Usage in Applications

### Basic Usage

```bash
python pipeline/template-engine.py \
  --app-config app/app-config.yaml \
  --template-repo https://bitbucket.company.com/templates/ecs-templates.git \
  --template-version v1.2.0 \
  --octopus-format
```

### In CI/CD Pipeline

```yaml
# GitHub Actions example
- name: Generate task definition
  run: |
    python pipeline/template-engine.py \
      --app-config app/app-config.yaml \
      --template-repo ${{ secrets.TEMPLATE_REPO_URL }} \
      --template-version ${{ secrets.TEMPLATE_VERSION }} \
      --octopus-format
```

## Template Versioning

### Version Strategy

Templates are versioned using Git tags:
- `v1.0.0` - Initial version
- `v1.1.0` - Added health check support
- `v1.2.0` - Added EventBridge rules
- `v2.0.0` - Breaking changes

### Pinning Versions

Applications can pin to specific versions:

```bash
# Pin to specific version
--template-version v1.2.0

# Use latest from branch
--template-version main

# Use specific commit
--template-version abc123def
```

### Version Compatibility

- **Major versions** (v1.x.x → v2.x.x): May have breaking changes
- **Minor versions** (v1.1.x → v1.2.x): New features, backward compatible
- **Patch versions** (v1.2.0 → v1.2.1): Bug fixes

## Template Repository Setup

### 1. Create Repository

```bash
# In Bitbucket/GitHub/GitLab
# Create new repository: company/ecs-templates
```

### 2. Initial Structure

```bash
mkdir -p templates/ecs
# Copy templates from template-repo/ directory
git add templates/
git commit -m "Initial templates"
git tag v1.0.0
git push origin main --tags
```

### 3. Access Control

- **Read Access**: All developers/applications
- **Write Access**: Platform/DevOps team only
- **Branch Protection**: Require PR reviews for main branch

## Application Integration

### Step 1: Add Template Engine

Copy `pipeline/template-engine.py` to your application repository.

### Step 2: Configure CI/CD

Add template repository URL and version to CI/CD secrets:

**GitHub Actions Secrets**:
- `TEMPLATE_REPO_URL`: `https://bitbucket.company.com/templates/ecs-templates.git`
- `TEMPLATE_VERSION`: `v1.2.0` (or `main` for latest)

**Bitbucket Variables**:
- `TEMPLATE_REPO_URL`: `https://bitbucket.company.com/templates/ecs-templates.git`
- `TEMPLATE_VERSION`: `v1.2.0`

### Step 3: Update Pipeline

Add template fetching step:

```yaml
- name: Generate task definition
  run: |
    python pipeline/template-engine.py \
      --app-config app/app-config.yaml \
      --template-repo ${{ secrets.TEMPLATE_REPO_URL }} \
      --template-version ${{ secrets.TEMPLATE_VERSION }} \
      --octopus-format
```

## Template Updates

### Process

1. **Update Template**: Make changes in template repository
2. **Test Locally**: Test with sample application
3. **Create PR**: Submit pull request for review
4. **Merge**: Merge to main branch
5. **Tag Version**: Create new Git tag (e.g., `v1.3.0`)
6. **Notify Teams**: Announce new template version
7. **Applications Update**: Applications update `TEMPLATE_VERSION` when ready

### Backward Compatibility

- Maintain backward compatibility when possible
- Document breaking changes in release notes
- Provide migration guide for major versions

## Fallback to Local Templates

If template repository is unavailable, fall back to local templates:

```bash
# Template engine will use local templates if repo fetch fails
python pipeline/template-engine.py \
  --app-config app/app-config.yaml \
  --templates-dir templates  # Local fallback
```

## Security Considerations

### Repository Access

- Use SSH keys or access tokens for private repositories
- Rotate credentials regularly
- Use read-only access for applications

### Template Validation

- Validate templates before committing
- Use CI/CD to test templates
- Review changes before merging

### Version Pinning

- Pin to specific versions in production
- Use `main` branch only in development
- Test new template versions before upgrading

## Best Practices

1. **Version Pinning**: Pin to specific versions in production
2. **Testing**: Test template changes with sample apps
3. **Documentation**: Document template variables and usage
4. **Changelog**: Maintain changelog for template versions
5. **Migration Guides**: Provide guides for breaking changes

## Troubleshooting

### Template Repository Not Found

```bash
# Check repository URL
echo $TEMPLATE_REPO_URL

# Test access
git ls-remote $TEMPLATE_REPO_URL

# Check credentials
git config --global credential.helper store
```

### Template Version Not Found

```bash
# List available tags
git ls-remote --tags $TEMPLATE_REPO_URL

# Use specific commit instead
git clone $TEMPLATE_REPO_URL
cd ecs-templates
git checkout <commit-hash>
```

### Template Rendering Fails

```bash
# Check template syntax
python -c "from jinja2 import Template; Template(open('template.yaml.tpl').read())"

# Validate app-config.yaml
python -c "import yaml; yaml.safe_load(open('app-config.yaml'))"
```

## Migration from Local Templates

If you have templates in each application repository:

1. **Extract Templates**: Copy templates to centralized repo
2. **Version**: Tag initial version (v1.0.0)
3. **Update Applications**: Change CI/CD to use template repo
4. **Remove Local Templates**: Delete templates from app repos
5. **Test**: Verify all applications work correctly

## Example Workflow

```bash
# 1. Developer updates app-config.yaml
vim app/app-config.yaml

# 2. Commit and push
git commit -m "Update app configuration"
git push

# 3. CI/CD pipeline:
#    - Clones template repository
#    - Generates task definition
#    - Uploads to Octopus

# 4. Octopus deploys to ECS
```

## Next Steps

1. Set up template repository in Bitbucket/GitHub
2. Add initial templates
3. Tag first version (v1.0.0)
4. Update one application to use templates
5. Gradually migrate other applications

