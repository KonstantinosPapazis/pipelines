import os
import json
import logging
from enum import Enum
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class AppType(Enum):
    CONTAINER = "Containerized App"
    UVICORN = "Uvicorn App"
    ZIP = "Zip Artifact"
    UNKNOWN = "Unknown"

class PipelineOrchestrator:
    def __init__(self, project_path: str):
        self.project_path = Path(project_path)

    def detect_app_type(self) -> AppType:
        """
        Analyzes the project structure to determine the application type.
        """
        if not self.project_path.exists():
            logger.error(f"Project path {self.project_path} does not exist.")
            return AppType.UNKNOWN

        # Check for Dockerfile -> Containerized
        if (self.project_path / "Dockerfile").exists():
            logger.info("Dockerfile found. Detected App Type: CONTAINER")
            return AppType.CONTAINER

        # Check for Uvicorn/FastAPI indicators
        # This is a heuristic: looking for main.py or app.py and checking content for 'fastapi' or 'uvicorn'
        for filename in ["main.py", "app.py"]:
            file_path = self.project_path / filename
            if file_path.exists():
                try:
                    content = file_path.read_text()
                    if "fastapi" in content.lower() or "uvicorn" in content.lower():
                        logger.info(f"{filename} with fastapi/uvicorn found. Detected App Type: UVICORN")
                        return AppType.UVICORN
                except Exception as e:
                    logger.warning(f"Could not read {filename}: {e}")

        # Default fallback
        logger.info("No specific indicators found. Defaulting to: ZIP")
        return AppType.ZIP

    def generate_ecs_task_definition(self, app_name: str, image_uri: str = "PLACEHOLDER_IMAGE_URI"):
        """
        Generates an ECS Task Definition JSON file using a Jinja2 template.
        """
        try:
            from jinja2 import Environment, FileSystemLoader
        except ImportError:
            logger.error("jinja2 module not found. Please install it to use templating.")
            return

        # Default values
        context = {
            "app_name": app_name,
            "image_uri": image_uri,
            "cpu": "256",
            "memory": "512",
            "deployment_type": "service", # Default to service
            "log_level": "#{LOG_LEVEL}"   # Default to Octopus placeholder
        }

        # Check for overrides in pyproject.toml
        pyproject_path = self.project_path / "pyproject.toml"
        if pyproject_path.exists():
            try:
                import toml
                data = toml.load(pyproject_path)
                if "tool" in data and "pipeline" in data["tool"]:
                    pipeline_config = data["tool"]["pipeline"]
                    
                    # Extract env vars separately
                    env_vars = pipeline_config.pop("env", {})
                    context["env_vars"] = env_vars

                    # Extract secrets separately
                    secrets = pipeline_config.pop("secrets", {})
                    context["secrets"] = secrets
                    
                    # Update rest of context with overrides
                    context.update(pipeline_config)
                    logger.info(f"Applied overrides from pyproject.toml: {pipeline_config}")
                    if env_vars:
                        logger.info(f"Found {len(env_vars)} custom environment variables.")
                    if secrets:
                        logger.info(f"Found {len(secrets)} secrets.")
            except ImportError:
                logger.warning("toml module not found. Skipping pyproject.toml parsing for overrides.")
            except Exception as e:
                logger.warning(f"Failed to parse pyproject.toml: {e}")

        # Load template
        # Template directory is now relative to the script itself, not the project path
        script_dir = Path(__file__).parent.resolve()
        template_dir = script_dir / "infra_templates"
        
        if not template_dir.exists():
             logger.error(f"Template directory {template_dir} not found.")
             return

        env = Environment(loader=FileSystemLoader(template_dir))
        try:
            template = env.get_template("ecs_task_def.j2")
            rendered_json = template.render(context)
            
            # Validate JSON
            json.loads(rendered_json)

            output_path = self.project_path / "task-definition.json"
            with open(output_path, 'w') as f:
                f.write(rendered_json)
            logger.info(f"ECS Task Definition generated at: {output_path}")
        except Exception as e:
            logger.error(f"Failed to render or write task definition: {e}")

    def run(self):
        logger.info(f"Starting analysis for project: {self.project_path}")
        app_type = self.detect_app_type()
        
        print(f"::set-output name=app_type::{app_type.value}")

        if app_type == AppType.CONTAINER:
            app_name = self.project_path.name
            logger.info(f"Generating ECS Task Definition for {app_name}...")
            self.generate_ecs_task_definition(app_name)
        else:
            logger.info(f"Skipping ECS Task Definition generation for {app_type.value}")

if __name__ == "__main__":
    import sys
    
    # Default to current directory if no argument provided
    path_arg = sys.argv[1] if len(sys.argv) > 1 else "."
    orchestrator = PipelineOrchestrator(path_arg)
    orchestrator.run()
