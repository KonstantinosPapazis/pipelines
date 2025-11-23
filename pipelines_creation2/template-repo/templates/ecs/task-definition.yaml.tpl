# ECS Task Definition Template
# Centralized template for ECS task definitions
# Version: {{ .TemplateVersion }}
# This template combines developer app-config.yaml with system configuration

apiVersion: ecs/v1
kind: TaskDefinition
metadata:
  name: {{ .AppConfig.metadata.name }}
  namespace: {{ .SystemConfig.namespace | default "default" }}

spec:
  family: {{ .AppConfig.metadata.name }}-{{ .SystemConfig.environment }}
  
  # Container definitions
  containerDefinitions:
    - name: {{ .AppConfig.metadata.name }}
      image: {{ .SystemConfig.imageRegistry }}/{{ .AppConfig.metadata.name }}:{{ .SystemConfig.imageTag }}
      
      # Resource limits from app config
      cpu: {{ .AppConfig.application.resources.cpu }}
      memory: {{ .AppConfig.application.resources.memory }}
      memoryReservation: {{ .AppConfig.application.resources.memory | int | mul 0.8 | int }}
      
      # Environment variables - merge app and system env vars
      environment:
        # Developer-defined environment variables
        {{- range .AppConfig.application.env }}
        - name: {{ .name }}
          value: {{ .value | quote }}
        {{- end }}
        
        # System-injected environment variables
        {{- range .SystemConfig.env }}
        - name: {{ .name }}
          value: {{ .value | quote }}
        {{- end }}
        
        # AWS-specific environment variables
        - name: AWS_REGION
          value: {{ .SystemConfig.awsRegion | quote }}
        - name: AWS_DEFAULT_REGION
          value: {{ .SystemConfig.awsRegion | quote }}
        - name: ENVIRONMENT
          value: {{ .SystemConfig.environment | quote }}
        - name: APP_NAME
          value: {{ .AppConfig.metadata.name | quote }}
        - name: APP_VERSION
          value: {{ .SystemConfig.imageTag | quote }}
      
      # Logging configuration
      logConfiguration:
        logDriver: {{ .AppConfig.logging.driver }}
        options:
          {{- range $key, $value := .AppConfig.logging.options }}
          {{ $key }}: {{ $value | quote }}
          {{- end }}
          awslogs-create-group: "true"
      
      # Health check (if enabled)
      {{- if .AppConfig.healthcheck.enabled }}
      healthCheck:
        command:
          {{- range .AppConfig.healthcheck.command }}
          - {{ . | quote }}
          {{- end }}
        interval: {{ .AppConfig.healthcheck.interval | default 30 }}
        timeout: {{ .AppConfig.healthcheck.timeout | default 5 }}
        retries: {{ .AppConfig.healthcheck.retries | default 3 }}
        startPeriod: {{ .AppConfig.healthcheck.startPeriod | default 60 }}
      {{- end }}
      
      # Essential container
      essential: true
      
      # Stop timeout
      stopTimeout: {{ .SystemConfig.stopTimeout | default 30 }}
  
  # Task execution role (system-managed)
  executionRoleArn: {{ .SystemConfig.executionRoleArn }}
  
  # Task role (for application permissions)
  taskRoleArn: {{ .SystemConfig.taskRoleArn }}
  
  # Network mode
  networkMode: {{ .SystemConfig.networkMode | default "awsvpc" }}
  
  # Requires compatibility
  requiresCompatibilities:
    - {{ .SystemConfig.launchType | default "FARGATE" }}
  
  # CPU and Memory at task level (for Fargate)
  cpu: {{ .AppConfig.application.resources.cpu | quote }}
  memory: {{ .AppConfig.application.resources.memory | quote }}
  
  # Tags
  tags:
    - key: Environment
      value: {{ .SystemConfig.environment }}
    - key: Application
      value: {{ .AppConfig.metadata.name }}
    - key: Version
      value: {{ .SystemConfig.imageTag }}
    - key: ManagedBy
      value: "pipeline-system"
    - key: TemplateVersion
      value: {{ .TemplateVersion | default "unknown" }}
    {{- range $key, $value := .SystemConfig.additionalTags }}
    - key: {{ $key }}
      value: {{ $value }}
    {{- end }}

