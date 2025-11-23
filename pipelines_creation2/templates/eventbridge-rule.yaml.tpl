# EventBridge Rule Template for Scheduled Tasks
# This template creates the CloudWatch Events rule for ECS scheduled tasks

apiVersion: events/v1
kind: Rule
metadata:
  name: {{ .AppConfig.schedule.rule_name }}-{{ .SystemConfig.environment }}
  namespace: {{ .SystemConfig.namespace | default "default" }}

spec:
  name: {{ .AppConfig.schedule.rule_name }}-{{ .SystemConfig.environment }}
  description: {{ .AppConfig.schedule.description }}
  scheduleExpression: {{ .AppConfig.schedule.schedule_expression | quote }}
  state: ENABLED
  
  # EventBridge target - ECS task
  targets:
    - id: "1"
      arn: {{ .SystemConfig.clusterArn }}
      roleArn: {{ .SystemConfig.eventBridgeRoleArn }}
      ecsParameters:
        taskDefinitionArn: {{ .SystemConfig.taskDefinitionArn }}
        launchType: {{ .SystemConfig.launchType | default "FARGATE" }}
        platformVersion: LATEST
        networkConfiguration:
          awsvpcConfiguration:
            subnets: {{ .SystemConfig.subnets | toJson }}
            securityGroups: {{ .SystemConfig.securityGroups | toJson }}
            assignPublicIp: {{ .SystemConfig.assignPublicIp | default "DISABLED" | upper }}
      input: "{}"

