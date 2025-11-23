# Corporate Pipeline Demo

This folder demonstrates the "Golden Path" architecture for a corporate environment.

## Structure

### 1. [platform_infra/](platform_infra/) (Owned by Infra Team)
Contains the shared tools and templates. Developers have read-only access.
*   `shared_pipeline_tools/`: The "Product".
    *   `pipeline_orchestrator.py`: The CLI tool.
    *   `infra_templates/`: The Jinja2 templates (e.g., ECS task definitions with sidecars).

### 2. [product_teams/](product_teams/) (Owned by Developers)
Contains the application repositories.
*   `payment_service/`: A sample Python application (formerly `demo_app`).
    *   `Dockerfile`: Defines the app image.
    *   `pyproject.toml`: Defines dependencies and pipeline overrides.

## How to Run (Developer Experience)

Imagine you are a developer working on the **Payment Service**. You want to generate the deployment artifacts.

1.  Navigate to the app directory:
    ```bash
    cd product_teams/payment_service
    ```

2.  Run the Orchestrator (simulating the CI pipeline):
    ```bash
    # We call the shared tool located in platform_infra
    uv run --with jinja2 --with toml ../../platform_infra/shared_pipeline_tools/pipeline_orchestrator.py .
    ```

3.  **Check the Output**:
    *   A `task-definition.json` will be generated in the current directory.
    *   Open it to see that it includes the **Datadog sidecar** (from the infra template) and your **App Image** (from the app context).

## Why this is better?
*   **You (Developer)** didn't have to write the JSON or know about the sidecar.
*   **Infra Team** can update the sidecar version in `platform_infra` and you get it automatically next time you run the build.
