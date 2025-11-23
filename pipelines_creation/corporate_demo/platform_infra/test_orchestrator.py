import sys
import unittest
import shutil
from pathlib import Path

# Add shared_pipeline_tools to path
sys.path.append(str(Path(__file__).parent / "shared_pipeline_tools"))

from pipeline_orchestrator import PipelineOrchestrator, AppType

class TestPipelineOrchestrator(unittest.TestCase):
    def setUp(self):
        self.test_dir = Path("mock_apps")
        if self.test_dir.exists():
            shutil.rmtree(self.test_dir)
        self.test_dir.mkdir()

    def tearDown(self):
        if self.test_dir.exists():
            shutil.rmtree(self.test_dir)

    def test_container_app_detection_and_generation(self):
        app_dir = self.test_dir / "container_app"
        app_dir.mkdir()
        (app_dir / "Dockerfile").touch()

        orchestrator = PipelineOrchestrator(str(app_dir))
        app_type = orchestrator.detect_app_type()
        
        self.assertEqual(app_type, AppType.CONTAINER)
        
        orchestrator.run()
        
        task_def_path = app_dir / "task-definition.json"
        self.assertTrue(task_def_path.exists(), "Task definition should be generated for container apps")

    def test_uvicorn_app_detection(self):
        app_dir = self.test_dir / "uvicorn_app"
        app_dir.mkdir()
        (app_dir / "main.py").write_text("import fastapi\napp = fastapi.FastAPI()")

        orchestrator = PipelineOrchestrator(str(app_dir))
        app_type = orchestrator.detect_app_type()
        
        self.assertEqual(app_type, AppType.UVICORN)
        
        orchestrator.run()
        
        task_def_path = app_dir / "task-definition.json"
        self.assertFalse(task_def_path.exists(), "Task definition should NOT be generated for uvicorn apps")

    def test_zip_app_detection(self):
        app_dir = self.test_dir / "zip_app"
        app_dir.mkdir()
        (app_dir / "random_file.txt").write_text("some content")

        orchestrator = PipelineOrchestrator(str(app_dir))
        app_type = orchestrator.detect_app_type()
        
        self.assertEqual(app_type, AppType.ZIP)
        
        orchestrator.run()
        
        task_def_path = app_dir / "task-definition.json"
        self.assertFalse(task_def_path.exists(), "Task definition should NOT be generated for zip apps")

    def test_templated_generation_with_overrides(self):
        app_dir = self.test_dir / "template_app"
        app_dir.mkdir()
        (app_dir / "Dockerfile").touch()
        
        # Create pyproject.toml with overrides
        (app_dir / "pyproject.toml").write_text("""
[tool.pipeline]
cpu = "1024"
memory = "2048"
""")

        orchestrator = PipelineOrchestrator(str(app_dir))
        orchestrator.run()
        
        task_def_path = app_dir / "task-definition.json"
        self.assertTrue(task_def_path.exists())
        
        import json
        with open(task_def_path) as f:
            data = json.load(f)
            
        self.assertEqual(data["cpu"], "1024")
        self.assertEqual(data["memory"], "2048")
        self.assertEqual(data["family"], "template_app")
        
        # Check for sidecar (from template)
        container_names = [c["name"] for c in data["containerDefinitions"]]
        self.assertIn("datadog-agent", container_names)

    def test_cron_deployment_type(self):
        app_dir = self.test_dir / "cron_app"
        app_dir.mkdir()
        (app_dir / "Dockerfile").touch()
        
        # Create pyproject.toml with cron type
        (app_dir / "pyproject.toml").write_text("""
[tool.pipeline]
deployment_type = "cron"
""")

        orchestrator = PipelineOrchestrator(str(app_dir))
        orchestrator.run()
        
        task_def_path = app_dir / "task-definition.json"
        self.assertTrue(task_def_path.exists())
        
        import json
        with open(task_def_path) as f:
            data = json.load(f)
            
        # Verify NO port mappings for cron
        app_container = next(c for c in data["containerDefinitions"] if c["name"] == "cron_app")
        self.assertNotIn("portMappings", app_container)

if __name__ == "__main__":
    unittest.main()
