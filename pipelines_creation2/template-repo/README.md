# ECS Template Repository

This is the **centralized template repository** that hosts all ECS task definition templates and related infrastructure templates.

## Purpose

- **Single Source of Truth**: All templates are versioned and maintained in one place
- **Consistency**: Ensures all applications use the same template structure
- **Easy Updates**: Update templates once, all apps benefit
- **Version Control**: Template versions can be pinned per application

## Structure

```
template-repo/
├── templates/
│   ├── ecs/
│   │   ├── task-definition.yaml.tpl
│   │   └── eventbridge-rule.yaml.tpl
│   └── versions.yaml          # Template version metadata
├── README.md
└── .gitignore
```

## Usage in Applications

Applications reference this repository during CI/CD:

```bash
# Clone template repo
git clone https://bitbucket.company.com/templates/ecs-templates.git templates-repo
cd templates-repo
git checkout v1.2.0  # Pin to specific version

# Generate task definition
python pipeline/template-engine.py \
  --app-config app/app-config.yaml \
  --template-repo ./templates-repo \
  --template-version v1.2.0
```

## Template Versioning

Templates are versioned using Git tags:
- `v1.0.0` - Initial version
- `v1.1.0` - Added health check support
- `v1.2.0` - Added EventBridge rule templates

Applications can pin to specific versions for stability.

## Updating Templates

1. Make changes to templates
2. Test with a sample application
3. Commit changes
4. Tag new version: `git tag v1.3.0 && git push origin v1.3.0`
5. Update applications to use new version (or let them use latest)

## Template Variables

Templates use Jinja2 syntax and expect:
- `AppConfig`: Application configuration from `app-config.yaml`
- `SystemConfig`: System configuration from CI/CD environment variables

