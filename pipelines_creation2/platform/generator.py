#!/usr/bin/env python3
"""
Application Generator
Generates application structure from templates
"""
import yaml
from pathlib import Path
from typing import Dict, Any


class ApplicationGenerator:
    """Generate application structure"""
    
    TEMPLATES = {
        'ecs-scheduled-task': {
            'dockerfile': """# Multi-stage build for Python application
FROM python:3.11-slim as builder

WORKDIR /app

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \\
    build-essential \\
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# Final stage
FROM python:3.11-slim

WORKDIR /app

# Copy installed packages from builder
COPY --from=builder /root/.local /root/.local

# Copy application code
COPY src/ ./src/
COPY app.py .

# Set PATH to include local bin
ENV PATH=/root/.local/bin:$PATH

# Run as non-root user
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# Default command
CMD ["python", "app.py"]
""",
            'app_config': """metadata:
  name: {app_name}
  version: "1.0.0"
  description: "{app_name} - ECS Scheduled Task"

application:
  dockerfile: Dockerfile
  build_context: .
  
  runtime:
    type: python
    version: "3.11"
  
  resources:
    cpu: 256      # CPU units (256 = 0.25 vCPU)
    memory: 512   # Memory in MB
  
  env:
    - name: LOG_LEVEL
      value: "INFO"
  
  iam_permissions:
    - s3:ListAllMyBuckets

schedule:
  enabled: true
  rule_name: {app_name}-weekly
  schedule_expression: "cron(0 2 ? * SUN *)"  # Every Sunday at 2 AM UTC
  description: "Run once per week"

healthcheck:
  enabled: false

logging:
  driver: awslogs
  options:
    awslogs-group: "/ecs/{app_name}"
    awslogs-region: "us-east-1"
    awslogs-stream-prefix: "ecs"
""",
            'app_py': """#!/usr/bin/env python3
\"\"\"
{app_name} - ECS Scheduled Task
\"\"\"
import os
import sys
from datetime import datetime

def main():
    \"\"\"Main application logic\"\"\"
    print(f"[{{datetime.utcnow().isoformat()}}] {app_name} started")
    
    # Add your application logic here
    
    print(f"[{{datetime.utcnow().isoformat()}}] {app_name} completed")

if __name__ == '__main__':
    main()
""",
            'requirements': """# Application dependencies
# Add your Python dependencies here
"""
        }
    }
    
    def generate_app_structure(self, app_name: str, app_type: str, output_dir: Path):
        """Generate application structure"""
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        template = self.TEMPLATES.get(app_type)
        if not template:
            raise ValueError(f"Unknown application type: {app_type}")
        
        # Create directory structure
        (output_dir / "src").mkdir(exist_ok=True)
        
        # Generate files
        (output_dir / "Dockerfile").write_text(template['dockerfile'])
        (output_dir / "app-config.yaml").write_text(
            template['app_config'].format(app_name=app_name)
        )
        (output_dir / "app.py").write_text(
            template['app_py'].format(app_name=app_name)
        )
        (output_dir / "requirements.txt").write_text(template['requirements'])
        (output_dir / "src" / "__init__.py").write_text("# Application source package\n")
        
        # Create .gitignore
        gitignore = """__pycache__/
*.pyc
*.pyo
*.pyd
.Python
env/
venv/
.venv
*.log
.git
.gitignore
.env
.idea/
.vscode/
generated/
packages/
"""
        (output_dir / ".gitignore").write_text(gitignore)
        
        # Create README
        readme = f"""# {app_name}

ECS Scheduled Task Application

## Quick Start

```bash
# Validate configuration
platform validate

# Build Docker image
platform build

# Package application
platform package

# Generate task definition
platform generate-task-def
```

## Configuration

Edit `app-config.yaml` to configure:
- Resource requirements (CPU, memory)
- Environment variables
- Scheduling (cron expression)
- IAM permissions

## Development

```bash
# Install dependencies
pip install -r requirements.txt

# Run locally
python app.py
```
"""
        (output_dir / "README.md").write_text(readme)

