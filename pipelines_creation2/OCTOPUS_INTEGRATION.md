# Octopus Deploy Integration Guide

This guide explains how to integrate the generated task definitions with Octopus Deploy.

## Overview

The pipeline generates ECS task definitions in a format that Octopus can consume. The task definition JSON is created by combining:
1. **Developer configuration** (`app-config.yaml`)
2. **System configuration** (from CI/CD environment variables)
3. **Centralized templates** (from template repository)

## Generated Files

After running the template engine, you'll have:

```
generated/
└── dev/
    ├── s3-bucket-counter-task-definition.json          # Standard ECS format
    └── s3-bucket-counter-task-definition-octopus.json # Octopus-specific format
```

## Octopus Format

The `--octopus-format` flag generates an additional file with metadata:

```json
{
  "taskDefinition": {
    "family": "s3-bucket-counter-dev",
    "containerDefinitions": [...],
    "executionRoleArn": "...",
    "taskRoleArn": "...",
    ...
  },
  "metadata": {
    "appName": "s3-bucket-counter",
    "version": "1.0.0",
    "environment": "dev",
    "templateVersion": "v1.2.0"
  }
}
```

## Integration Options

### Option 1: Direct Task Definition Upload

1. **In CI/CD Pipeline**:
   ```bash
   # Generate task definition
   python pipeline/template-engine.py \
     --app-config app/app-config.yaml \
     --template-repo $TEMPLATE_REPO_URL \
     --template-version $TEMPLATE_VERSION \
     --octopus-format
   
   # Upload to Octopus as artifact
   octo pack --id=s3-bucket-counter-task-def \
     --format=Zip \
     --include=generated/dev/s3-bucket-counter-task-definition-octopus.json
   ```

2. **In Octopus Deploy**:
   - Create a "Deploy ECS Task Definition" step
   - Reference the uploaded package
   - Use the `taskDefinition` field from the JSON

### Option 2: Octopus Variable Set

1. **Generate task definition in CI/CD**
2. **Extract values and set as Octopus variables**:
   ```bash
   # Extract task definition JSON
   TASK_DEF=$(cat generated/dev/s3-bucket-counter-task-definition.json)
   
   # Set in Octopus
   octo set-variable \
     --project="MyProject" \
     --name="EcsTaskDefinition" \
     --value="$TASK_DEF"
   ```

3. **Use in Octopus deployment step**

### Option 3: Trigger Octopus with Task Definition

1. **Generate task definition**
2. **Trigger Octopus deployment**:
   ```bash
   octo create-release \
     --project="MyProject" \
     --package="s3-bucket-counter-task-def:${VERSION}" \
     --deployto="Dev"
   ```

## CI/CD Pipeline Integration

### GitHub Actions

```yaml
- name: Generate task definition for Octopus
  run: |
    python pipeline/template-engine.py \
      --app-config app/app-config.yaml \
      --template-repo ${{ secrets.TEMPLATE_REPO_URL }} \
      --template-version ${{ secrets.TEMPLATE_VERSION }} \
      --octopus-format

- name: Upload to Octopus
  run: |
    octo pack --id=${APP_NAME}-task-def \
      --format=Zip \
      --include=generated/${{ env.ENVIRONMENT }}/*-octopus.json \
      --version=${{ env.IMAGE_TAG }}
    
    octo push --package=${APP_NAME}-task-def.zip \
      --server=${{ secrets.OCTOPUS_SERVER }} \
      --apiKey=${{ secrets.OCTOPUS_API_KEY }}
```

### Bitbucket Pipelines

```yaml
- step:
    name: Generate and Upload to Octopus
    script:
      - python3 pipeline/template-engine.py \
          --app-config app/app-config.yaml \
          --template-repo $TEMPLATE_REPO_URL \
          --template-version $TEMPLATE_VERSION \
          --octopus-format
      
      - octo pack --id=${APP_NAME}-task-def \
          --format=Zip \
          --include=generated/$ENVIRONMENT/*-octopus.json
      
      - octo push --package=${APP_NAME}-task-def.zip \
          --server=$OCTOPUS_SERVER \
          --apiKey=$OCTOPUS_API_KEY
```

### Jenkins

```groovy
stage('Generate Task Definition') {
    steps {
        sh '''
            python pipeline/template-engine.py \
              --app-config app/app-config.yaml \
              --template-repo ${TEMPLATE_REPO_URL} \
              --template-version ${TEMPLATE_VERSION} \
              --octopus-format
        '''
    }
}

stage('Upload to Octopus') {
    steps {
        sh '''
            octo pack --id=${APP_NAME}-task-def \
              --format=Zip \
              --include=generated/${ENVIRONMENT}/*-octopus.json
            
            octo push --package=${APP_NAME}-task-def.zip \
              --server=${OCTOPUS_SERVER} \
              --apiKey=${OCTOPUS_API_KEY}
        '''
    }
}
```

## Octopus Deployment Step Configuration

### Step 1: Deploy ECS Task Definition

1. **Add Step**: "Deploy AWS ECS Task Definition"
2. **Task Definition Source**: 
   - Select "From a package"
   - Choose the uploaded package
   - Path: `s3-bucket-counter-task-definition-octopus.json`
3. **Task Definition JSON Path**: `taskDefinition`
4. **Region**: Use variable `#{AWS.Region}`
5. **Register Task Definition**: Yes

### Step 2: Update ECS Service (if applicable)

If deploying to an ECS service (not just scheduled tasks):

1. **Add Step**: "Deploy AWS ECS Service"
2. **Service Name**: `#{App.Name}`
3. **Cluster**: `#{AWS.ECS.Cluster}`
4. **Task Definition**: Reference from previous step

### Step 3: Environment Variables

Octopus can still manage environment variables:

1. **Add Step**: "Set Variables"
2. **Variables**:
   ```
   App.Database.Url = #{Database.Url}
   App.Api.Key = #{Api.Key}
   ```

These will be merged with the task definition during deployment.

## Environment Variable Handling

### Developer-Defined Variables

In `app-config.yaml`:
```yaml
application:
  env:
    - name: DATABASE_URL
      value: "${DATABASE_URL}"  # Octopus will substitute
```

### System Variables

Set in Octopus variable sets:
- `AWS_REGION`
- `ENVIRONMENT`
- `CLUSTER_ARN`
- `EXECUTION_ROLE_ARN`
- `TASK_ROLE_ARN`

### Octopus Variable Substitution

Octopus will substitute variables in the task definition:
- `#{Variable.Name}` format
- Applied during deployment
- Supports scoping (environment, tenant, etc.)

## Best Practices

1. **Version Control**: Pin template versions in CI/CD
2. **Validation**: Validate task definitions before uploading
3. **Testing**: Test in dev environment first
4. **Rollback**: Keep previous task definition versions
5. **Monitoring**: Monitor deployments in CloudWatch

## Troubleshooting

### Task Definition Not Found

- Check package was uploaded successfully
- Verify file path in Octopus step
- Check package version matches

### Variable Substitution Fails

- Verify variable names match exactly
- Check variable scoping (environment, tenant)
- Ensure variables are defined in Octopus

### Deployment Fails

- Check AWS credentials in Octopus
- Verify IAM roles exist
- Check CloudWatch logs for errors
- Validate task definition JSON syntax

## Migration from Old System

If migrating from existing Octopus setup:

1. **Extract current task definitions** from Octopus
2. **Convert to app-config.yaml** format
3. **Test generation** with new templates
4. **Compare outputs** with existing definitions
5. **Gradually migrate** applications

## Example: Complete Workflow

```bash
# 1. Developer commits app-config.yaml
git commit -m "Update app configuration"

# 2. CI/CD pipeline runs
# - Builds Docker image
# - Generates task definition from templates
# - Uploads to Octopus

# 3. Octopus deployment
# - Retrieves task definition package
# - Substitutes environment variables
# - Registers task definition in ECS
# - Updates service (if applicable)
```

## Next Steps

1. Set up template repository
2. Configure CI/CD to use templates
3. Create Octopus project with deployment steps
4. Test with one application
5. Migrate remaining applications

