#!/usr/bin/env python3
"""
Octopus Deploy Integration
Prepares task definition for Octopus Deploy consumption
"""
import json
import sys
from pathlib import Path


def prepare_octopus_package(task_def_path: str, output_path: str = None):
    """
    Prepare task definition for Octopus Deploy.
    
    Octopus can consume the task definition JSON directly, but we can also
    create a package with metadata for better integration.
    """
    task_def_path = Path(task_def_path)
    
    if not task_def_path.exists():
        print(f"Error: Task definition not found: {task_def_path}", file=sys.stderr)
        sys.exit(1)
    
    # Load task definition
    with open(task_def_path, 'r') as f:
        task_def = json.load(f)
    
    # Extract app name from filename
    app_name = task_def_path.stem.replace('-task-definition', '')
    
    # Create Octopus-ready format
    octopus_package = {
        'TaskDefinition': task_def,
        'PackageId': app_name,
        'Version': task_def.get('containerDefinitions', [{}])[0].get('image', '').split(':')[-1] if task_def.get('containerDefinitions') else 'latest'
    }
    
    # Write output
    if output_path:
        output_file = Path(output_path)
    else:
        output_file = task_def_path.parent / f"{app_name}-octopus.json"
    
    with open(output_file, 'w') as f:
        json.dump(octopus_package, f, indent=2)
    
    print(f"Octopus package created: {output_file}")
    print(f"\nTo use in Octopus:")
    print(f"1. Upload {output_file} as a package")
    print(f"2. Use 'Deploy ECS Task Definition' step")
    print(f"3. Reference the TaskDefinition field from the package")
    
    return output_file


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Prepare task definition for Octopus Deploy')
    parser.add_argument('task-definition', help='Path to generated task definition JSON')
    parser.add_argument('--output', help='Output path for Octopus package')
    
    args = parser.parse_args()
    prepare_octopus_package(getattr(args, 'task-definition'), args.output)

