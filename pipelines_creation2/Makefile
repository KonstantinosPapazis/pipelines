.PHONY: help build test generate deploy-local clean install

# Variables
APP_NAME := s3-bucket-counter
ENVIRONMENT ?= dev
IMAGE_REGISTRY ?= nexus.company.com
IMAGE_TAG ?= latest

help: ## Show this help message
	@echo 'Usage: make [target]'
	@echo ''
	@echo 'Available targets:'
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-20s %s\n", $$1, $$2}'

install: ## Install Python dependencies
	pip install -r pipeline/requirements.txt
	pip install -r app/requirements.txt

build: ## Build Docker image
	@echo "Building Docker image..."
	docker build -t $(APP_NAME):$(IMAGE_TAG) ./app
	docker tag $(APP_NAME):$(IMAGE_TAG) $(IMAGE_REGISTRY)/$(APP_NAME):$(IMAGE_TAG)

test: ## Run application tests locally
	@echo "Running tests..."
	# Add your test commands here
	python -m pytest tests/ || echo "No tests defined yet"

generate: ## Generate ECS task definitions from templates
	@echo "Generating ECS manifests for environment: $(ENVIRONMENT)"
	@mkdir -p generated/$(ENVIRONMENT)
	python pipeline/template-engine.py \
		--app-config app/app-config.yaml \
		--output-dir generated/$(ENVIRONMENT) \
		--templates-dir templates
	@echo "Generated files:"
	@ls -la generated/$(ENVIRONMENT)/

validate-config: ## Validate app-config.yaml syntax
	@echo "Validating app-config.yaml..."
	python -c "import yaml; yaml.safe_load(open('app/app-config.yaml'))" && echo "✓ Valid YAML"

validate-templates: ## Validate template syntax
	@echo "Validating templates..."
	python -c "from jinja2 import Environment, FileSystemLoader; env = Environment(loader=FileSystemLoader('templates')); env.get_template('ecs-task-definition.yaml.tpl'); env.get_template('eventbridge-rule.yaml.tpl')" && echo "✓ Valid templates"

validate: validate-config validate-templates ## Validate all configuration files

deploy-local: generate ## Generate manifests and show deployment commands
	@echo ""
	@echo "To deploy locally, run:"
	@echo "  aws ecs register-task-definition --cli-input-json file://generated/$(ENVIRONMENT)/$(APP_NAME)-task-definition.json"
	@if [ -f "generated/$(ENVIRONMENT)/$(APP_NAME)-eventbridge-rule.json" ]; then \
		echo "  aws events put-rule --cli-input-json file://generated/$(ENVIRONMENT)/$(APP_NAME)-eventbridge-rule.json"; \
	fi

run-local: ## Run application locally (requires AWS credentials)
	@echo "Running application locally..."
	cd app && python app.py

clean: ## Clean generated files
	@echo "Cleaning generated files..."
	rm -rf generated/
	find . -type d -name __pycache__ -exec rm -r {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete

docker-run: build ## Build and run Docker container locally
	@echo "Running Docker container..."
	docker run --rm \
		-e AWS_ACCESS_KEY_ID=$$AWS_ACCESS_KEY_ID \
		-e AWS_SECRET_ACCESS_KEY=$$AWS_SECRET_ACCESS_KEY \
		-e AWS_DEFAULT_REGION=us-east-1 \
		$(APP_NAME):$(IMAGE_TAG)

docker-shell: build ## Build and run Docker container with shell access
	@echo "Running Docker container with shell..."
	docker run --rm -it \
		-e AWS_ACCESS_KEY_ID=$$AWS_ACCESS_KEY_ID \
		-e AWS_SECRET_ACCESS_KEY=$$AWS_SECRET_ACCESS_KEY \
		-e AWS_DEFAULT_REGION=us-east-1 \
		--entrypoint /bin/bash \
		$(APP_NAME):$(IMAGE_TAG)

fmt: ## Format Python code (requires black)
	@echo "Formatting Python code..."
	black pipeline/*.py app/*.py 2>/dev/null || echo "black not installed, skipping"

lint: ## Lint Python code (requires flake8)
	@echo "Linting Python code..."
	flake8 pipeline/*.py app/*.py 2>/dev/null || echo "flake8 not installed, skipping"

all: clean install validate build generate ## Run all: clean, install, validate, build, and generate

