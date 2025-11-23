#!/usr/bin/env python3
"""
Application Packager
Packages applications into deployable artifacts
"""
import json
import yaml
import tarfile
import zipfile
import shutil
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime
import hashlib


class ApplicationPackager:
    """Package applications for deployment"""
    
    def package(self, app_path: Path, output_dir: str = "packages", 
                version: Optional[str] = None) -> Path:
        """
        Package application into deployable artifact
        
        Returns:
            Path to created package file
        """
        app_path = Path(app_path)
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        # Load configuration
        with open(app_path / "app-config.yaml") as f:
            config = yaml.safe_load(f)
        
        app_name = config['metadata']['name']
        app_version = version or config['metadata']['version']
        
        # Create package directory
        package_name = f"{app_name}-{app_version}"
        package_dir = output_path / package_name
        package_dir.mkdir(exist_ok=True)
        
        # Copy application files
        self._copy_application_files(app_path, package_dir)
        
        # Generate metadata
        metadata = self._generate_metadata(app_path, config, app_version)
        with open(package_dir / "metadata.json", 'w') as f:
            json.dump(metadata, f, indent=2)
        
        # Create package archive
        package_file = output_path / f"{package_name}.tar.gz"
        self._create_archive(package_dir, package_file)
        
        # Create checksum
        checksum = self._calculate_checksum(package_file)
        with open(output_path / f"{package_name}.sha256", 'w') as f:
            f.write(f"{checksum}  {package_file.name}\n")
        
        return package_file
    
    def _copy_application_files(self, app_path: Path, package_dir: Path):
        """Copy application files to package directory"""
        # Copy app-config.yaml
        shutil.copy2(app_path / "app-config.yaml", package_dir / "app-config.yaml")
        
        # Copy Dockerfile
        if (app_path / "Dockerfile").exists():
            shutil.copy2(app_path / "Dockerfile", package_dir / "Dockerfile")
        
        # Copy source code (if src directory exists)
        src_dir = app_path / "src"
        if src_dir.exists():
            shutil.copytree(src_dir, package_dir / "src", dirs_exist_ok=True)
        
        # Copy requirements files
        for req_file in ["requirements.txt", "package.json", "go.mod", "Cargo.toml"]:
            if (app_path / req_file).exists():
                shutil.copy2(app_path / req_file, package_dir / req_file)
        
        # Copy application entry point
        for entry in ["app.py", "main.py", "index.js", "main.go"]:
            if (app_path / entry).exists():
                shutil.copy2(app_path / entry, package_dir / entry)
    
    def _generate_metadata(self, app_path: Path, config: Dict, version: str) -> Dict:
        """Generate package metadata"""
        return {
            'packageName': config['metadata']['name'],
            'version': version,
            'description': config['metadata'].get('description', ''),
            'type': config.get('application', {}).get('type', 'ecs-scheduled-task'),
            'resources': config['application']['resources'],
            'createdAt': datetime.utcnow().isoformat(),
            'files': self._list_package_files(app_path),
            'checksum': None  # Will be calculated after archive creation
        }
    
    def _list_package_files(self, app_path: Path) -> list:
        """List files included in package"""
        files = []
        for file_path in app_path.rglob('*'):
            if file_path.is_file() and not self._should_exclude(file_path):
                files.append(str(file_path.relative_to(app_path)))
        return sorted(files)
    
    def _should_exclude(self, file_path: Path) -> bool:
        """Check if file should be excluded from package"""
        exclude_patterns = [
            '.git', '__pycache__', '.venv', 'venv', 'env',
            '.pytest_cache', '.mypy_cache', 'node_modules',
            'generated', 'packages', '.idea', '.vscode'
        ]
        return any(pattern in str(file_path) for pattern in exclude_patterns)
    
    def _create_archive(self, package_dir: Path, archive_path: Path):
        """Create tar.gz archive"""
        with tarfile.open(archive_path, 'w:gz') as tar:
            tar.add(package_dir, arcname=package_dir.name, recursive=True)
    
    def _calculate_checksum(self, file_path: Path) -> str:
        """Calculate SHA256 checksum"""
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()
    
    def unpack(self, package_file: Path, output_dir: Path):
        """Unpack application package"""
        output_dir.mkdir(parents=True, exist_ok=True)
        
        with tarfile.open(package_file, 'r:gz') as tar:
            tar.extractall(output_dir)
        
        return output_dir / package_file.stem.replace('.tar.gz', '')

