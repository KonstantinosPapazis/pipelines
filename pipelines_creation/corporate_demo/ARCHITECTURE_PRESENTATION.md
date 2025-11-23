# Corporate Pipeline Architecture: The "Golden Path"

## 1. Executive Summary
We are moving from a fragmented, complex pipeline approach to a **Platform Engineering** model.
*   **Goal**: Simplify the developer experience while enforcing infrastructure standards.
*   **Solution**: A shared `pipeline_orchestrator` tool that abstracts complexity.
*   **Benefit**: Developers focus on code; Infrastructure teams control the standards (sidecars, security, logging) centrally.

## 2. Architecture Diagram

```mermaid
flowchart TD
    subgraph Developer["Developer Domain (Product Teams)"]
        Repo[App Repository]
        Config[pyproject.toml]
        Code[Source Code]
    end

    subgraph CI["CI Pipeline (Jenkins)"]
        Checkout[Checkout App]
        CloneTools[Clone Shared Tools]
        Orchestrator[Run Pipeline Orchestrator]
        Build[Docker Build]
        Package[Zip Artifacts]
    end

    subgraph Infra["Infrastructure Domain (Platform Team)"]
        SharedRepo[Shared Pipeline Tools Repo]
        Logic[pipeline_orchestrator.py]
        Templates[Jinja2 Templates]
    end

    subgraph CD["CD Pipeline (Octopus Deploy)"]
        Octopus[Octopus Release]
        Deploy[Deploy to ECS]
    end

    Repo --> Checkout
    SharedRepo --> CloneTools
    Checkout --> Orchestrator
    CloneTools --> Orchestrator
    Config --> Orchestrator
    Logic --> Orchestrator
    Templates --> Orchestrator
    Orchestrator -->|Generates| TaskDef[task-definition.json]
    TaskDef --> Package
    Build --> Package
    Package --> Octopus
    Octopus --> Deploy
```

## 3. The "Golden Path" Workflow

### A. The Developer Contract (`pyproject.toml`)
Developers only need to define *what* their app is, not *how* it runs.
```toml
[tool.pipeline]
deployment_type = "service" # or "cron"
cpu = "1024"
memory = "2048"

[tool.pipeline.env]
DB_HOST = "db.prod.internal"
API_KEY = "#{Octopus.ApiKey}" # Secret placeholder
```

### B. The Infrastructure Standard (`ecs_task_def.j2`)
The Infra team maintains the "Golden Template". This ensures every app gets:
*   Standard Logging (`awslogs`)
*   Security Sidecars (`datadog-agent`, `firelens`, etc.)
*   Correct IAM Roles
*   Dynamic Region Support (`#{AWS_REGION}`)

## 4. Deep Dive: `pipeline_orchestrator.py`

The orchestrator is the brain of the operation. Here is how it works:

### Step 1: App Detection
It scans the repository to determine the application type.
*   **Logic**: Checks for `Dockerfile` -> `CONTAINER`. Checks for `main.py` -> `UVICORN`.
*   **Why**: Different apps need different build artifacts.

### Step 2: Configuration Loading
It reads `pyproject.toml` to get developer overrides.
*   **Logic**: Uses `toml.load()`.
*   **Feature**: Extracts `[tool.pipeline]` for CPU/Memory and `[tool.pipeline.env]` for environment variables.

### Step 3: Context Merging
It merges the **Developer Context** (App Name, Image, Env Vars) with the **Infrastructure Defaults**.
*   **Default**: `deployment_type="service"`, `cpu="256"`.
*   **Override**: If dev sets `cpu="1024"`, it takes precedence.

### Step 4: Template Rendering
It uses **Jinja2** to generate the final JSON.
*   **Logic**: `template.render(context)`.
*   **Intelligence**:
    *   If `deployment_type == "cron"`, it **removes** port mappings.
    *   It loops through `env_vars` to add them to the container definition.
    *   It injects `#{AWS_REGION}` for Octopus.

### Step 5: Artifact Generation
It writes `task-definition.json`.
*   **Result**: A valid, compliant ECS Task Definition ready for deployment.

## 5. Benefits Summary

| Feature | Old Way (Terraform in App Repo) | New Way (Golden Path) |
| :--- | :--- | :--- |
| **Complexity** | High (Devs need AWS knowledge) | **Low** (Devs just write code) |
| **Maintenance** | Hard (Update 100 repos to change a sidecar) | **Easy** (Update 1 template) |
| **Standardization** | Low (Copy-paste drift) | **High** (Enforced by template) |
| **Security** | Variable | **Consistent** (IAM, Sidecars built-in) |

## 6. Multi-Region & Multi-Account Strategy

The most powerful feature of this architecture is **"Build Once, Deploy Anywhere"**.

### The Problem
Your app needs different config for different regions:
*   **US-East-1**: `DB_HOST = "db-us.internal"`
*   **EU-Central-1**: `DB_HOST = "db-eu.internal"`

### The Solution: The Placeholder Pattern

1.  **Developer Intent**: In `pyproject.toml`, the developer declares *that* they need a variable, but not *what* the value is.
    ```toml
    [tool.pipeline.env]
    DB_HOST = "#{DB_HOST}"
    ```

2.  **Build Artifact**: The generated `task-definition.json` contains the literal string `#{DB_HOST}`.

3.  **Deployment (Octopus)**: You define a single variable `DB_HOST` in Octopus but give it multiple values based on **Scope**.
    *   **Value**: `db-us.internal` -> **Scope**: `us-east-1`
    *   **Value**: `db-eu.internal` -> **Scope**: `eu-central-1`

4.  **Runtime**: When Octopus deploys to the US, it injects the US value. When it deploys to EU, it injects the EU value. **No code changes required.**
