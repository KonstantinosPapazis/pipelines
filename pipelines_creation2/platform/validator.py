#!/usr/bin/env python3
"""
Application Validator
Validates application configuration and structure
"""
import yaml
from pathlib import Path
from typing import Dict, List, Any
import json


class ApplicationValidator:
    """Validate application configuration and structure"""
    
    REQUIRED_FIELDS = {
        'metadata': ['name', 'version'],
        'application': ['resources']
    }
    
    REQUIRED_FILES = ['app-config.yaml', 'Dockerfile']
    
    def validate(self, app_path: Path) -> Dict[str, Any]:
        """
        Validate application
        
        Returns:
            Dict with 'valid' (bool), 'errors' (list), 'warnings' (list)
        """
        app_path = Path(app_path)
        errors = []
        warnings = []
        
        # Check required files
        for file in self.REQUIRED_FILES:
            if not (app_path / file).exists():
                errors.append(f"Required file missing: {file}")
        
        # Validate app-config.yaml
        config_path = app_path / "app-config.yaml"
        if config_path.exists():
            config_errors, config_warnings = self._validate_config(config_path)
            errors.extend(config_errors)
            warnings.extend(config_warnings)
        
        # Validate Dockerfile
        dockerfile_path = app_path / "Dockerfile"
        if dockerfile_path.exists():
            dockerfile_errors = self._validate_dockerfile(dockerfile_path)
            errors.extend(dockerfile_errors)
        
        # Validate application structure
        structure_warnings = self._validate_structure(app_path)
        warnings.extend(structure_warnings)
        
        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings
        }
    
    def _validate_config(self, config_path: Path) -> tuple[List[str], List[str]]:
        """Validate app-config.yaml"""
        errors = []
        warnings = []
        
        try:
            with open(config_path) as f:
                config = yaml.safe_load(f)
        except yaml.YAMLError as e:
            return [f"Invalid YAML: {e}"], []
        
        # Check required fields
        for section, fields in self.REQUIRED_FIELDS.items():
            if section not in config:
                errors.append(f"Missing section: {section}")
                continue
            
            for field in fields:
                if field not in config[section]:
                    errors.append(f"Missing field: {section}.{field}")
        
        # Validate metadata
        if 'metadata' in config:
            metadata = config['metadata']
            
            # Validate version format (semantic versioning)
            if 'version' in metadata:
                version = metadata['version']
                if not self._is_valid_version(version):
                    warnings.append(f"Version '{version}' may not follow semantic versioning")
        
        # Validate resources
        if 'application' in config and 'resources' in config['application']:
            resources = config['application']['resources']
            
            if 'cpu' in resources:
                cpu = resources['cpu']
                if not isinstance(cpu, int) or cpu < 256 or cpu % 256 != 0:
                    warnings.append("CPU should be in 256 CPU units (0.25 vCPU increments)")
            
            if 'memory' in resources:
                memory = resources['memory']
                if not isinstance(memory, int) or memory < 512:
                    warnings.append("Memory should be at least 512 MB")
                
                # Check CPU:Memory ratio
                if 'cpu' in resources:
                    cpu = resources['cpu']
                    memory_mb = resources['memory']
                    # Fargate requires specific CPU:Memory combinations
                    valid_combinations = [
                        (256, 512), (256, 1024), (256, 2048),
                        (512, 1024), (512, 2048), (512, 4096),
                        (1024, 2048), (1024, 4096), (1024, 8192),
                        (2048, 4096), (2048, 8192), (2048, 16384),
                        (4096, 8192), (4096, 16384), (4096, 30720)
                    ]
                    if (cpu, memory_mb) not in valid_combinations:
                        warnings.append(f"CPU:Memory combination ({cpu}:{memory_mb}) may not be valid for Fargate")
        
        # Validate schedule if present
        if 'schedule' in config and config['schedule'].get('enabled', False):
            schedule = config['schedule']
            if 'schedule_expression' not in schedule:
                errors.append("schedule.schedule_expression required when schedule.enabled=true")
            elif not self._is_valid_cron(schedule['schedule_expression']):
                warnings.append(f"Schedule expression may not be valid: {schedule['schedule_expression']}")
        
        return errors, warnings
    
    def _validate_dockerfile(self, dockerfile_path: Path) -> List[str]:
        """Validate Dockerfile"""
        errors = []
        
        with open(dockerfile_path) as f:
            content = f.read()
        
        # Check for basic requirements
        if 'FROM' not in content:
            errors.append("Dockerfile missing FROM instruction")
        
        # Check for security best practices
        if 'USER root' in content and 'USER' not in content.split('USER root')[1]:
            errors.append("Dockerfile should not run as root")
        
        return errors
    
    def _validate_structure(self, app_path: Path) -> List[str]:
        """Validate application structure"""
        warnings = []
        
        # Check for source directory
        if not (app_path / "src").exists() and not any(app_path.glob("*.py")):
            warnings.append("No source code directory or Python files found")
        
        # Check for requirements file
        if not (app_path / "requirements.txt").exists():
            warnings.append("No requirements.txt found (Python apps should include this)")
        
        return warnings
    
    def _is_valid_version(self, version: str) -> bool:
        """Check if version follows semantic versioning"""
        parts = version.split('.')
        if len(parts) != 3:
            return False
        try:
            for part in parts:
                int(part)
            return True
        except ValueError:
            return False
    
    def _is_valid_cron(self, expression: str) -> bool:
        """Basic cron expression validation"""
        # Remove 'cron(' and ')' if present
        expr = expression.replace('cron(', '').replace(')', '').strip()
        parts = expr.split()
        
        # EventBridge cron has 6 fields
        if len(parts) != 6:
            return False
        
        return True

