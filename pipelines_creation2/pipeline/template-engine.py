#!/usr/bin/env python3
"""
Template Engine - Helm-like templating system for ECS applications
Combines developer app-config.yaml with system configuration to generate
AWS resource definitions (task definitions, EventBridge rules, etc.)

Supports fetching templates from a centralized Git repository.
"""
import yaml
import json
import os
import sys
import subprocess
import shutil
import tempfile
from pathlib import Path
from typing import Dict, Any, Optional
import jinja2
import argparse


class TemplateEngine:
    """Helm-like template engine for ECS applications"""
    
    def __init__(self, templates_dir: str = "templates", template_repo: str = None, template_version: str = None):
        """
        Initialize template engine.
        
        Args:
            templates_dir: Local directory containing templates (fallback)
            template_repo: Git repository URL for templates (e.g., https://bitbucket.company.com/templates/ecs-templates.git)
            template_version: Git tag/branch/commit to use (e.g., v1.2.0, main, abc123)
        """
        self.template_repo = template_repo
        self.template_version = template_version or "main"
        self.templates_dir = None
        self.temp_dir = None
        
        # If template_repo is provided, clone it
        if template_repo:
            self.templates_dir = self._fetch_template_repo(template_repo, self.template_version)
        else:
            # Use local templates directory
            self.templates_dir = Path(templates_dir)
        
        # Ensure templates directory exists
        if not self.templates_dir.exists():
            raise ValueError(f"Templates directory not found: {self.templates_dir}")
        
        # Set up Jinja2 environment
        # Try templates/ecs first (template repo structure), then templates (local), then root
        template_paths = [
            self.templates_dir / "templates" / "ecs",
            self.templates_dir / "templates",
            self.templates_dir
        ]
        
        # Find which path exists
        template_path = None
        for path in template_paths:
            if path.exists():
                template_path = path
                break
        
        if template_path is None:
            raise ValueError(f"No templates found in: {self.templates_dir}")
        
        self.jinja_env = jinja2.Environment(
            loader=jinja2.FileSystemLoader(str(template_path)),
            trim_blocks=True,
            lstrip_blocks=True
        )
        # Add custom filters
        self.jinja_env.filters['toJson'] = json.dumps
        self.jinja_env.filters['mul'] = lambda x, y: x * y
    
    def _fetch_template_repo(self, repo_url: str, version: str) -> Path:
        """Clone template repository and checkout specified version"""
        temp_dir = tempfile.mkdtemp(prefix="ecs-templates-")
        self.temp_dir = temp_dir
        
        try:
            print(f"Cloning template repository: {repo_url}")
            # Clone repository
            subprocess.run(
                ["git", "clone", "--depth", "1", repo_url, temp_dir],
                check=True,
                capture_output=True
            )
            
            # Checkout specific version if not main/master
            if version and version not in ["main", "master"]:
                print(f"Checking out template version: {version}")
                subprocess.run(
                    ["git", "-C", temp_dir, "checkout", version],
                    check=True,
                    capture_output=True
                )
            
            return Path(temp_dir)
        except subprocess.CalledProcessError as e:
            raise RuntimeError(f"Failed to fetch template repository: {e.stderr.decode()}")
    
    def __del__(self):
        """Clean up temporary directory if created"""
        if self.temp_dir and os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def load_app_config(self, config_path: str) -> Dict[str, Any]:
        """Load application configuration from YAML"""
        with open(config_path, 'r') as f:
            return yaml.safe_load(f)
    
    def load_system_config(self, config_path: str = None) -> Dict[str, Any]:
        """Load system configuration from file or environment variables"""
        if config_path and os.path.exists(config_path):
            with open(config_path, 'r') as f:
                return yaml.safe_load(f)
        
        # Load from environment variables (CI/CD pipeline sets these)
        return {
            'environment': os.getenv('ENVIRONMENT', 'dev'),
            'namespace': os.getenv('NAMESPACE', 'default'),
            'awsRegion': os.getenv('AWS_REGION', 'us-east-1'),
            'imageRegistry': os.getenv('IMAGE_REGISTRY', 'nexus.company.com'),
            'imageTag': os.getenv('IMAGE_TAG', 'latest'),
            'clusterArn': os.getenv('CLUSTER_ARN', ''),
            'executionRoleArn': os.getenv('EXECUTION_ROLE_ARN', ''),
            'taskRoleArn': os.getenv('TASK_ROLE_ARN', ''),
            'eventBridgeRoleArn': os.getenv('EVENTBRIDGE_ROLE_ARN', ''),
            'launchType': os.getenv('LAUNCH_TYPE', 'FARGATE'),
            'networkMode': os.getenv('NETWORK_MODE', 'awsvpc'),
            'subnets': os.getenv('SUBNETS', '').split(',') if os.getenv('SUBNETS') else [],
            'securityGroups': os.getenv('SECURITY_GROUPS', '').split(',') if os.getenv('SECURITY_GROUPS') else [],
            'assignPublicIp': os.getenv('ASSIGN_PUBLIC_IP', 'DISABLED'),
            'stopTimeout': int(os.getenv('STOP_TIMEOUT', '30')),
            'additionalTags': self._parse_tags(os.getenv('ADDITIONAL_TAGS', '')),
            'env': self._parse_env_vars(os.getenv('SYSTEM_ENV_VARS', '')),
        }
    
    def _parse_tags(self, tags_str: str) -> Dict[str, str]:
        """Parse tags from string format: key1=value1,key2=value2"""
        tags = {}
        if tags_str:
            for tag in tags_str.split(','):
                if '=' in tag:
                    key, value = tag.split('=', 1)
                    tags[key.strip()] = value.strip()
        return tags
    
    def _parse_env_vars(self, env_str: str) -> list:
        """Parse environment variables from string format: KEY1=value1,KEY2=value2"""
        env_vars = []
        if env_str:
            for env_var in env_str.split(','):
                if '=' in env_var:
                    name, value = env_var.split('=', 1)
                    env_vars.append({
                        'name': name.strip(),
                        'value': value.strip()
                    })
        return env_vars
    
    def render_template(self, template_name: str, app_config: Dict, system_config: Dict) -> str:
        """Render a template with app and system configuration"""
        template = self.jinja_env.get_template(template_name)
        
        # Add template version to context
        context = {
            'AppConfig': app_config,
            'SystemConfig': system_config,
            'TemplateVersion': self.template_version
        }
        
        return template.render(**context)
    
    def generate_all(self, app_config_path: str, output_dir: str, system_config_path: str = None, octopus_format: bool = False):
        """
        Generate all templates for an application.
        
        Args:
            app_config_path: Path to app-config.yaml
            output_dir: Output directory for generated files
            system_config_path: Optional path to system-config.yaml
            octopus_format: If True, generate Octopus-specific format
        """
        app_config = self.load_app_config(app_config_path)
        system_config = self.load_system_config(system_config_path)
        
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        # Generate task definition
        # Try different template names for compatibility
        template_names = [
            'task-definition.yaml.tpl',
            'ecs-task-definition.yaml.tpl',
            'task-definition.tpl'
        ]
        
        task_def = None
        for template_name in template_names:
            try:
                task_def = self.render_template(template_name, app_config, system_config)
                break
            except jinja2.TemplateNotFound:
                continue
        
        if task_def is None:
            raise ValueError(f"Task definition template not found. Tried: {template_names}")
        
        # Convert YAML-like output to JSON (ECS uses JSON)
        task_def_dict = yaml.safe_load(task_def)
        
        # Extract the spec part (ECS task definition format)
        ecs_task_def = task_def_dict.get('spec', task_def_dict)
        
        if octopus_format:
            # Generate Octopus-specific format
            octopus_path = output_path / f"{app_config['metadata']['name']}-task-definition-octopus.json"
            octopus_format = {
                'taskDefinition': ecs_task_def,
                'metadata': {
                    'appName': app_config['metadata']['name'],
                    'version': app_config['metadata'].get('version', 'unknown'),
                    'environment': system_config.get('environment', 'unknown'),
                    'templateVersion': self.template_version
                }
            }
            with open(octopus_path, 'w') as f:
                json.dump(octopus_format, f, indent=2)
            print(f"Generated (Octopus format): {octopus_path}")
        
        # Standard ECS format
        task_def_path = output_path / f"{app_config['metadata']['name']}-task-definition.json"
        with open(task_def_path, 'w') as f:
            json.dump(ecs_task_def, f, indent=2)
        
        print(f"Generated: {task_def_path}")
        
        # Generate EventBridge rule if scheduling is enabled
        if app_config.get('schedule', {}).get('enabled', False):
            rule_template_names = [
                'eventbridge-rule.yaml.tpl',
                'eventbridge-rule.tpl'
            ]
            
            rule = None
            for template_name in rule_template_names:
                try:
                    rule = self.render_template(template_name, app_config, system_config)
                    break
                except jinja2.TemplateNotFound:
                    continue
            
            if rule is None:
                print(f"Warning: EventBridge rule template not found. Skipping rule generation.")
                return output_path
            
            rule_path = output_path / f"{app_config['metadata']['name']}-eventbridge-rule.json"
            rule_dict = yaml.safe_load(rule)
            with open(rule_path, 'w') as f:
                json.dump(rule_dict, f, indent=2)
            
            print(f"Generated: {rule_path}")
        
        return output_path


def main():
    parser = argparse.ArgumentParser(description='Generate ECS task definitions from templates')
    parser.add_argument('--app-config', required=True, help='Path to app-config.yaml')
    parser.add_argument('--output-dir', default='generated', help='Output directory for generated files')
    parser.add_argument('--system-config', help='Path to system-config.yaml (optional, uses env vars if not provided)')
    parser.add_argument('--templates-dir', default='templates', help='Local directory containing templates (fallback)')
    parser.add_argument('--template-repo', help='Git repository URL for templates (e.g., https://bitbucket.company.com/templates/ecs-templates.git)')
    parser.add_argument('--template-version', default='main', help='Template version/tag/branch to use (default: main)')
    parser.add_argument('--octopus-format', action='store_true', help='Generate Octopus-specific format')
    
    args = parser.parse_args()
    
    engine = TemplateEngine(
        templates_dir=args.templates_dir,
        template_repo=args.template_repo,
        template_version=args.template_version
    )
    engine.generate_all(
        app_config_path=args.app_config,
        output_dir=args.output_dir,
        system_config_path=args.system_config,
        octopus_format=args.octopus_format
    )


if __name__ == '__main__':
    main()

