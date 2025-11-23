# Pipeline Architecture Guide: The "Shared Tooling" Model

This document outlines the architecture for our new pipeline creation process. It is designed to decouple **Infrastructure Standards** (owned by the Infra Team) from **Application Logic** (owned by Developers).

## The Core Concept
We are moving from a model where every app defines its own deployment logic to a **Shared Tooling** model. The Infra Team provides a "Product" (the Pipeline Orchestrator) that Developers consume in their CI pipelines.

### Architecture Diagram

```mermaid
graph TD
    subgraph "Infra Team (Restricted)"
        A[Infra Repo] -->|Publishes| B[Shared Pipeline Tools]
        B --> C[Orchestrator Script]
        B --> D[ECS Templates (Jinja2)]
    end

    subgraph "Developer Team (App Repos)"
        E[Demo App] -->|CI Pipeline| F[Run Orchestrator]
        F -->|Reads| C
        F -->|Reads| D
        F -->|Generates| G[task-definition.json]
    end

    G -->|Deploy| H[Octopus / GitHub Actions]
```

## Repository Structure

### 1. `shared_pipeline_tools` (Infra Owned)
This repository contains the "Golden Path" logic and templates. Developers have **Read-Only** access (or consume it as a package).

*   **`pipeline_orchestrator.py`**: The brain. It detects app types (Container, Uvicorn, Zip) and generates artifacts.
*   **`infra_templates/`**: The blueprints. Contains Jinja2 templates (e.g., `ecs_task_def.j2`) with company-standard configurations like:
    *   Datadog Sidecars
    *   Logging Drivers (Firelens/Fluentbit)
    *   IAM Roles
    *   Proxy Settings

### 2. `app_repo` (Developer Owned)
Standard application repositories (e.g., `demo_app`). They contain *only* the application code and minimal config.

*   **`Dockerfile`**: Defines the container image.
*   **`pyproject.toml`**: (Optional) Defines pipeline overrides.

## Workflows

### Developer Workflow
Developers focus on their code. They don't need to know about sidecars or IAM roles.

1.  **Write Code**: Create `main.py` and `Dockerfile`.
2.  **Configure (Optional)**: If the app needs more CPU/RAM, add it to `pyproject.toml`:
    ```toml
    [tool.pipeline]
    cpu = "1024"
    memory = "2048"
    ```
3.  **Push**: The CI pipeline automatically runs the orchestrator:
    ```bash
    # CI Step
    uv run --with jinja2 --with toml ../shared_pipeline_tools/pipeline_orchestrator.py .
    ```
4.  **Result**: A valid `task-definition.json` is generated and ready for deployment.

> [!NOTE]
> **Artifact Lifecycle**: The `task-definition.json` is a **Build Artifact**. It is generated ephemeral in the CI environment to be passed to the deployment step. It should **not** be committed to the Git repository. Add it to `.gitignore`.

### Infrastructure Workflow
The Infra Team maintains the standards without blocking developers.

1.  **Update Standards**: To upgrade the Datadog agent version, Infra updates `infra_templates/ecs_task_def.j2`.
2.  **Release**: The change is pushed to `shared_pipeline_tools`.
3.  **Adoption**: All applications automatically get the new version on their next build/deploy. **No mass-PRs required.**

## Benefits

| Benefit | Description |
| :--- | :--- |
| **Standardization** | Every app uses the exact same base configuration (logging, monitoring, security). |
| **Security** | Developers cannot accidentally remove security sidecars or change restricted IAM roles. |
| **Simplicity** | Developers don't need to write complex JSON/YAML files. They just write code. |
| **Agility** | Infra can roll out global changes (e.g., new logging endpoint) by updating one template. |
| **Tool Agnostic** | The output is a standard AWS JSON artifact. It works with Jenkins, Octopus, GitHub Actions, or any other deployer. |
