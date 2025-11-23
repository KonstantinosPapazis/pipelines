#!/usr/bin/env python3
"""
Platform Engineering CLI
A self-service tool for developers to package and deploy applications
"""
import argparse
import json
import sys
import os
import yaml
from pathlib import Path
import subprocess
import shutil
from typing import Dict, Any, Optional
from datetime import datetime

from .packager import ApplicationPackager
from .validator import ApplicationValidator
from .generator import ApplicationGenerator


class PlatformCLI:
    """Platform Engineering CLI for application management"""
    
    def __init__(self):
        self.packager = ApplicationPackager()
        self.validator = ApplicationValidator()
        self.generator = ApplicationGenerator()
    
    def init(self, app_name: str, app_type: str = "ecs-scheduled-task", output_dir: str = "."):
        """Initialize a new application"""
        print(f"🚀 Initializing {app_type} application: {app_name}")
        
        app_dir = Path(output_dir) / app_name
        if app_dir.exists():
            print(f"❌ Error: Directory {app_dir} already exists")
            sys.exit(1)
        
        app_dir.mkdir(parents=True)
        
        # Generate application structure
        self.generator.generate_app_structure(
            app_name=app_name,
            app_type=app_type,
            output_dir=app_dir
        )
        
        print(f"✅ Application '{app_name}' initialized in {app_dir}")
        print(f"\nNext steps:")
        print(f"  cd {app_name}")
        print(f"  platform validate")
        print(f"  platform package")
    
    def validate(self, app_dir: str = "."):
        """Validate application configuration"""
        app_path = Path(app_dir)
        config_path = app_path / "app-config.yaml"
        
        if not config_path.exists():
            print(f"❌ Error: app-config.yaml not found in {app_dir}")
            sys.exit(1)
        
        print(f"🔍 Validating application configuration...")
        
        results = self.validator.validate(app_path)
        
        if results['valid']:
            print("✅ Application configuration is valid")
            if results.get('warnings'):
                for warning in results['warnings']:
                    print(f"  ⚠️  {warning}")
        else:
            print("❌ Validation failed:")
            for error in results['errors']:
                print(f"  ❌ {error}")
            sys.exit(1)
    
    def package(self, app_dir: str = ".", output_dir: str = "packages", version: Optional[str] = None):
        """Package application for deployment"""
        app_path = Path(app_dir)
        
        print(f"📦 Packaging application...")
        
        # Validate first
        if not self.validator.validate(app_path)['valid']:
            print("❌ Validation failed. Fix errors before packaging.")
            sys.exit(1)
        
        # Load config
        with open(app_path / "app-config.yaml") as f:
            config = yaml.safe_load(f)
        
        app_name = config['metadata']['name']
        
        # Package application
        package_path = self.packager.package(
            app_path=app_path,
            output_dir=output_dir,
            version=version
        )
        
        print(f"✅ Application packaged: {package_path}")
        print(f"\nPackage contents:")
        print(f"  - Docker image: {app_name}:{config['metadata']['version']}")
        print(f"  - Task definition: Ready for Octopus")
        print(f"  - Configuration: Validated")
        print(f"\nNext step: Deploy via CI/CD pipeline")
    
    def build(self, app_dir: str = ".", push: bool = False):
        """Build Docker image"""
        app_path = Path(app_dir)
        config_path = app_path / "app-config.yaml"
        
        if not config_path.exists():
            print(f"❌ Error: app-config.yaml not found")
            sys.exit(1)
        
        with open(config_path) as f:
            config = yaml.safe_load(f)
        
        app_name = config['metadata']['name']
        version = config['metadata']['version']
        
        print(f"🔨 Building Docker image: {app_name}:{version}")
        
        # Build Docker image
        dockerfile_path = app_path / "Dockerfile"
        if not dockerfile_path.exists():
            print(f"❌ Error: Dockerfile not found")
            sys.exit(1)
        
        image_tag = f"{app_name}:{version}"
        registry = os.getenv('IMAGE_REGISTRY', 'localhost:5000')
        full_tag = f"{registry}/{image_tag}"
        
        try:
            subprocess.run(
                ["docker", "build", "-t", image_tag, "-t", full_tag, str(app_path)],
                check=True
            )
            print(f"✅ Image built: {image_tag}")
            
            if push:
                print(f"📤 Pushing to registry...")
                subprocess.run(["docker", "push", full_tag], check=True)
                print(f"✅ Image pushed: {full_tag}")
        except subprocess.CalledProcessError as e:
            print(f"❌ Build failed: {e}")
            sys.exit(1)
    
    def generate_task_def(self, app_dir: str = ".", output_dir: str = "generated", 
                         template_repo: Optional[str] = None, template_version: str = "main"):
        """Generate ECS task definition"""
        app_path = Path(app_dir)
        
        print(f"📝 Generating task definition...")
        
        # Use template engine
        import sys
        sys.path.insert(0, str(Path(__file__).parent.parent))
        # Import template engine (handle both naming conventions)
        try:
            from pipeline.template_engine import TemplateEngine
        except ImportError:
            # Try alternative import path
            import importlib.util
            spec = importlib.util.spec_from_file_location(
                "template_engine",
                Path(__file__).parent.parent / "pipeline" / "template-engine.py"
            )
            template_engine_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(template_engine_module)
            TemplateEngine = template_engine_module.TemplateEngine
        
        engine = TemplateEngine(
            template_repo=template_repo or os.getenv('TEMPLATE_REPO_URL'),
            template_version=template_version or os.getenv('TEMPLATE_VERSION', 'main')
        )
        
        engine.generate_all(
            app_config_path=str(app_path / "app-config.yaml"),
            output_dir=output_dir,
            octopus_format=True
        )
        
        print(f"✅ Task definition generated in {output_dir}")
    
    def status(self, app_dir: str = "."):
        """Show application status"""
        app_path = Path(app_dir)
        config_path = app_path / "app-config.yaml"
        
        if not config_path.exists():
            print(f"❌ Error: app-config.yaml not found")
            sys.exit(1)
        
        with open(config_path) as f:
            config = yaml.safe_load(f)
        
        print(f"📊 Application Status")
        print(f"  Name: {config['metadata']['name']}")
        print(f"  Version: {config['metadata']['version']}")
        print(f"  Type: {config.get('application', {}).get('type', 'unknown')}")
        print(f"  Resources: {config['application']['resources']['cpu']} CPU, {config['application']['resources']['memory']} MB")
        
        # Check files
        print(f"\n📁 Files:")
        required_files = ['Dockerfile', 'app-config.yaml']
        for file in required_files:
            exists = (app_path / file).exists()
            status = "✅" if exists else "❌"
            print(f"  {status} {file}")
        
        # Validation status
        results = self.validator.validate(app_path)
        print(f"\n🔍 Validation: {'✅ Valid' if results['valid'] else '❌ Invalid'}")


def main():
    import os
    
    parser = argparse.ArgumentParser(
        description='Platform Engineering CLI - Package and deploy applications',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  platform init my-app                    # Initialize new application
  platform validate                       # Validate configuration
  platform package                        # Package for deployment
  platform build                          # Build Docker image
  platform generate-task-def              # Generate task definition
  platform status                         # Show application status
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Commands')
    
    # Init command
    init_parser = subparsers.add_parser('init', help='Initialize new application')
    init_parser.add_argument('name', help='Application name')
    init_parser.add_argument('--type', default='ecs-scheduled-task', 
                            choices=['ecs-scheduled-task', 'ecs-service', 'lambda'],
                            help='Application type')
    init_parser.add_argument('--output-dir', default='.', help='Output directory')
    
    # Validate command
    validate_parser = subparsers.add_parser('validate', help='Validate application')
    validate_parser.add_argument('--app-dir', default='.', help='Application directory')
    
    # Package command
    package_parser = subparsers.add_parser('package', help='Package application')
    package_parser.add_argument('--app-dir', default='.', help='Application directory')
    package_parser.add_argument('--output-dir', default='packages', help='Output directory')
    package_parser.add_argument('--version', help='Override version')
    
    # Build command
    build_parser = subparsers.add_parser('build', help='Build Docker image')
    build_parser.add_argument('--app-dir', default='.', help='Application directory')
    build_parser.add_argument('--push', action='store_true', help='Push to registry')
    
    # Generate task definition
    gen_parser = subparsers.add_parser('generate-task-def', help='Generate task definition')
    gen_parser.add_argument('--app-dir', default='.', help='Application directory')
    gen_parser.add_argument('--output-dir', default='generated', help='Output directory')
    gen_parser.add_argument('--template-repo', help='Template repository URL')
    gen_parser.add_argument('--template-version', default='main', help='Template version')
    
    # Status command
    status_parser = subparsers.add_parser('status', help='Show application status')
    status_parser.add_argument('--app-dir', default='.', help='Application directory')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    cli = PlatformCLI()
    
    if args.command == 'init':
        cli.init(args.name, args.type, args.output_dir)
    elif args.command == 'validate':
        cli.validate(args.app_dir)
    elif args.command == 'package':
        cli.package(args.app_dir, args.output_dir, args.version)
    elif args.command == 'build':
        cli.build(args.app_dir, args.push)
    elif args.command == 'generate-task-def':
        cli.generate_task_def(args.app_dir, args.output_dir, 
                              args.template_repo, args.template_version)
    elif args.command == 'status':
        cli.status(args.app_dir)


if __name__ == '__main__':
    main()

