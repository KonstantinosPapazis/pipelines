# Migration Guide: From Jenkins/Octopus to Modern Pipeline

This guide helps you migrate from your current Jenkins (Amici/Dagger) + Octopus setup to the new pipeline system.

## Current State Analysis

### What You Have Now
- **Bitbucket**: Code repository
- **Jenkins**: Build system using Amici and Dagger
- **Nexus**: Container registry
- **Octopus**: Deployment tool with environment variable management
- **TOML file**: Semantic versioning rules
- **Terraform**: Infrastructure as code (separate repo)

### What You're Moving To
- **Bitbucket/GitHub/GitLab**: Code repository (your choice)
- **CI/CD Pipeline**: GitHub Actions, GitLab CI, or Jenkinsfile (without Amici/Dagger)
- **Nexus**: Container registry (same)
- **Template Engine**: Helm-like templating for ECS
- **Direct AWS Deployment**: No Octopus intermediary
- **YAML Configuration**: `app-config.yaml` instead of TOML

## Step-by-Step Migration

### Phase 1: Setup Infrastructure (Week 1)

1. **Create IAM Roles** (if not already exists)
   ```bash
   # These should be created by Terraform, but verify:
   # - ECS Task Execution Role
   # - ECS Task Role (with app-specific permissions)
   # - EventBridge Execution Role
   ```

2. **Set up CI/CD Secrets**
   - Container registry credentials
   - AWS credentials
   - ECS cluster information
   - Network configuration (subnets, security groups)

3. **Create Template Repository Structure**
   - Copy templates to a shared location (or keep per-repo)
   - Set up template engine in CI/CD environment

### Phase 2: Migrate One Application (Week 2)

Choose a simple, low-risk application for the first migration.

1. **Extract Current Configuration**
   ```bash
   # From Octopus, document:
   # - Environment variables
   # - Resource requirements
   # - Scheduling (if any)
   # - IAM permissions
   ```

2. **Create Dockerfile**
   ```dockerfile
   # Replace Amici/Dagger abstractions with explicit Dockerfile
   # Use multi-stage builds for optimization
   ```

3. **Create app-config.yaml**
   ```yaml
   # Convert Octopus variables to app-config.yaml
   # Document resource requirements
   # Define scheduling if needed
   ```

4. **Test Locally**
   ```bash
   # Build image
   docker build -t test-app ./app
   
   # Generate templates
   python pipeline/template-engine.py \
     --app-config app/app-config.yaml \
     --output-dir generated/test
   
   # Review generated files
   cat generated/test/*.json
   ```

5. **Deploy to Dev Environment**
   - Use new pipeline to deploy
   - Verify application works
   - Compare with old deployment

6. **Validate**
   - Check CloudWatch logs
   - Verify scheduled tasks run (if applicable)
   - Test application functionality

### Phase 3: Update CI/CD Pipeline (Week 3)

1. **Choose Your CI/CD System**
   - **Option A**: Keep Jenkins, remove Amici/Dagger
   - **Option B**: Migrate to GitHub Actions
   - **Option C**: Migrate to GitLab CI
   - **Option D**: Use Bitbucket Pipelines

2. **Configure Pipeline**
   - Set up build stage (Docker build/push)
   - Configure template generation
   - Set up deployment stage
   - Configure environment-specific deployments

3. **Test Pipeline**
   - Run pipeline on test branch
   - Verify all stages complete
   - Check artifact generation

### Phase 4: Migrate Remaining Applications (Weeks 4-8)

For each application:

1. **Document Current State**
   - Octopus variables → `app-config.yaml`
   - Resource requirements
   - Dependencies

2. **Create Dockerfile**
   - Remove Amici/Dagger dependencies
   - Use standard Docker best practices

3. **Update Repository**
   - Add `app-config.yaml`
   - Add `Dockerfile`
   - Update CI/CD configuration

4. **Deploy and Validate**
   - Deploy to dev first
   - Test thoroughly
   - Deploy to staging/prod

### Phase 5: Decommission Old System (Week 9+)

1. **Verify All Apps Migrated**
   - Audit all applications
   - Ensure none depend on old system

2. **Archive Old Configurations**
   - Export Octopus configurations
   - Document Jenkins jobs
   - Archive TOML files

3. **Remove Old Infrastructure**
   - Disable Octopus projects
   - Archive Jenkins jobs
   - Update documentation

## Configuration Mapping

### From Octopus Variables to app-config.yaml

**Octopus:**
```
Environment Variables:
  - DATABASE_URL = ${DatabaseConnectionString}
  - LOG_LEVEL = Info
  - API_KEY = ${ApiKey}
```

**app-config.yaml:**
```yaml
application:
  env:
    - name: DATABASE_URL
      value: "${DATABASE_URL}"  # Injected by system
    - name: LOG_LEVEL
      value: "INFO"
    - name: API_KEY
      value: "${API_KEY}"  # From secrets manager
```

### From TOML Versioning to Semantic Versioning

**Old TOML:**
```toml
[version]
major = 1
minor = 0
patch = 0
```

**New app-config.yaml:**
```yaml
metadata:
  version: "1.0.0"
```

**CI/CD handles versioning:**
- Base version from `app-config.yaml`
- Git commit SHA appended
- Branch name included for non-production

### From Amici/Dagger to Dockerfile

**Old (hidden in Amici/Dagger):**
- Build process abstracted away
- No visibility into build steps

**New Dockerfile:**
```dockerfile
FROM python:3.11-slim as builder
WORKDIR /app
COPY requirements.txt .
RUN pip install --user -r requirements.txt

FROM python:3.11-slim
COPY --from=builder /root/.local /root/.local
COPY . .
CMD ["python", "app.py"]
```

## Common Challenges and Solutions

### Challenge 1: Environment-Specific Configuration

**Problem**: Octopus handles environment variables per environment.

**Solution**: Use CI/CD environment variables and secrets:
```yaml
# In CI/CD pipeline
env:
  ENVIRONMENT: ${{ github.ref == 'refs/heads/main' && 'prod' || 'dev' }}
  DATABASE_URL: ${{ secrets.DATABASE_URL_DEV }}
```

### Challenge 2: Complex Build Processes

**Problem**: Amici/Dagger might have complex build logic.

**Solution**: Explicitly define in Dockerfile:
```dockerfile
# Multi-stage builds for optimization
# Clear build steps
# No hidden magic
```

### Challenge 3: Scheduled Tasks

**Problem**: Octopus might handle scheduling differently.

**Solution**: Use EventBridge rules via templates:
```yaml
schedule:
  enabled: true
  schedule_expression: "cron(0 2 ? * SUN *)"
```

### Challenge 4: IAM Permissions

**Problem**: Need to ensure applications have correct permissions.

**Solution**: 
1. Document in `app-config.yaml`:
   ```yaml
   iam_permissions:
     - s3:ListAllMyBuckets
   ```
2. Terraform creates task role with these permissions
3. Template engine injects role ARN

## Rollback Plan

If issues occur:

1. **Immediate Rollback**
   - Use Octopus to redeploy previous version
   - Keep old system running during migration

2. **Fix Issues**
   - Identify root cause
   - Update configuration/templates
   - Test in dev environment

3. **Re-attempt Migration**
   - Apply fixes
   - Re-run migration process

## Success Criteria

Migration is successful when:

- ✅ All applications deployed via new pipeline
- ✅ No dependency on Amici/Dagger
- ✅ All scheduled tasks running correctly
- ✅ Environment variables properly configured
- ✅ Monitoring and logging working
- ✅ Developers can deploy independently
- ✅ Old system decommissioned

## Support and Troubleshooting

### Getting Help

1. Check generated files in `generated/` directory
2. Review CloudWatch logs
3. Verify template generation output
4. Check CI/CD pipeline logs

### Common Issues

**Issue**: Template generation fails
- **Fix**: Validate YAML syntax, check required fields

**Issue**: Deployment fails
- **Fix**: Verify AWS credentials, check IAM roles

**Issue**: Scheduled task not running
- **Fix**: Check EventBridge rule, verify cron expression

## Timeline Estimate

- **Week 1**: Infrastructure setup
- **Week 2**: First application migration
- **Week 3**: CI/CD pipeline configuration
- **Weeks 4-8**: Remaining applications (1-2 per week)
- **Week 9+**: Decommission old system

**Total**: ~10-12 weeks for complete migration

## Next Steps

1. Review this guide with your team
2. Choose a pilot application
3. Set up infrastructure
4. Begin Phase 1

