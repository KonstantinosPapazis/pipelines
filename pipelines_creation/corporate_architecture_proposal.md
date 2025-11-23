# Corporate Pipeline Architecture: The "Golden Path" Strategy

## Executive Summary
To minimize developer friction and support overhead while maintaining strict infrastructure standards, we propose a **Platform Engineering** approach. Instead of exposing build tools (like Dagger or raw Docker/Terraform) directly to developers, we introduce an abstraction layer: the **Pipeline Orchestrator**.

This strategy, often called "Golden Paths" or "Paved Roads" (popularized by Spotify and Netflix), allows developers to focus entirely on application code while the Infrastructure team maintains control over the deployment logic.

## The Problem with the Current Approach (Amici/Dagger)
While tools like Dagger are powerful for reproducible builds, exposing them directly often leads to:
1.  **High Cognitive Load**: Developers must learn another tool/syntax.
2.  **Brittle Pipelines**: "Works on my machine" issues if the Dagger config drifts from CI.
3.  **Lack of Modularity**: As you noted, monolithic build definitions are hard to update globally.

## Proposed Solution: The "Orchestrator" Model

We treat the pipeline not as a script, but as a **Product** served to developers.

### Architecture Layers

#### Layer 1: The Developer Contract (Simple)
Developers interact with *one* configuration file (e.g., `pyproject.toml` or `pipeline.yaml`).
*   **Goal**: Zero boilerplate.
*   **Example**:
    ```toml
    [tool.pipeline]
    type = "container"
    cpu = "1024"  # Optional override
    ```

#### Layer 2: The Abstraction CLI (The Orchestrator)
A centralized tool (Python/Go) that runs in CI *and* locally.
*   **Responsibility**:
    *   Reads the "Contract".
    *   Detects context (Git branch, App type).
    *   **Generates** the complex artifacts (Dockerfiles, ECS JSONs, Helm Charts) dynamically.
*   **Why Python?**: Easier to maintain complex logic (conditionals, API calls) than Bash or YAML.

#### Layer 3: The Blueprints (Templates)
Jinja2/Helm templates owned strictly by Infra.
*   **Contains**: Security sidecars, Proxy configs, IAM roles, Logging drivers.
*   **Versioning**: Infra can update `v2` of a template, and all apps upgrade automatically on next build.

#### Layer 4: The Execution (Dumb Pipes)
GitHub Actions or Octopus simply run the CLI.
*   **Step**: `run: pipeline-orchestrator build --push`
*   **Benefit**: You can switch from Jenkins to GitHub Actions to GitLab CI without rewriting 100 app repos. You just change the "runner" that calls the CLI.

## Comparison

| Feature | Current (Amici/Dagger) | Proposed (Orchestrator) |
| :--- | :--- | :--- |
| **Developer Interface** | Complex build scripts | Simple Config (`pyproject.toml`) |
| **Updates** | Hard (PRs to 100 repos) | Easy (Update Shared Tool) |
| **Troubleshooting** | "Debug the Dagger graph" | "Run the CLI locally" |
| **Flexibility** | Tied to specific tool | Tool Agnostic (Generates standard JSON/YAML) |
| **Onboarding** | "Learn our build system" | "Write code, we handle the rest" |

## Implementation Roadmap

1.  **Centralize**: Move `pipeline_orchestrator.py` and `infra_templates` to a dedicated `platform-tools` repository.
2.  **Package**: Publish the orchestrator as an internal PyPI package or Docker image.
3.  **Standardize**: Define the "Contract" (e.g., strict `pyproject.toml` schema).
4.  **Migrate**: Update CI pipelines to simply install and run the tool.

## Conclusion
This solution is **highly scalable**. It reduces support because developers can't "break" the pipeline—they can only configure what you expose. It removes complexity by hiding the ECS/Docker machinery behind a simple, versioned interface.
