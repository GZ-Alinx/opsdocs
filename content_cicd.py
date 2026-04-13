# -*- coding: utf-8 -*-
"""灵王运维文档集合 — CI/CD 内容模块"""

PAGE_META = {
    "/docs/cicd/jenkins.html": {
        "title": "Jenkins 自动化构建",
        "description": "Jenkins 是最流行的开源自动化服务器，支持持续集成（CI）和持续交付（CD）。本节涵盖 Jenkins 的安装、配置、流水线编写、插件生态和最佳实践。",
        "current_path": "/docs/cicd/jenkins.html",
        "output_path": "docs/cicd/jenkins.html",
    },
    "/docs/cicd/argocd.html": {
        "title": "ArgoCD GitOps 部署",
        "description": "ArgoCD 是声明式的、GitOps 持续交付工具，用于在 Kubernetes 集群中自动部署应用程序。",
        "current_path": "/docs/cicd/argocd.html",
        "output_path": "docs/cicd/argocd.html",
    },
    "/docs/cicd/gitlab.html": {
        "title": "GitLab CI/CD",
        "description": "GitLab CI/CD 是 GitLab 内置的持续集成和持续交付功能，通过 .gitlab-ci.yml 文件定义流水线。",
        "current_path": "/docs/cicd/gitlab.html",
        "output_path": "docs/cicd/gitlab.html",
    },
    "/docs/cicd/tekton.html": {
        "title": "Tekton 流水线",
        "description": "Tekton 是一款云原生的 CI/CD 框架，原名 Knative Build，现为 CDF 持续交付基金会顶级项目。",
        "current_path": "/docs/cicd/tekton.html",
        "output_path": "docs/cicd/tekton.html",
    },
    "/docs/cicd/eks.html": {
        "title": "AWS EKS 集群",
        "description": "Amazon Elastic Kubernetes Service（EKS）是托管的 Kubernetes 服务，提供高可用、安全的 Kubernetes 控制面。",
        "current_path": "/docs/cicd/eks.html",
        "output_path": "docs/cicd/eks.html",
    },
    "/docs/cicd/pipeline.html": {
        "title": "Pipeline 设计与规范",
        "description": "本节介绍企业级 CI/CD 流水线的设计原则、架构模式、编码规范和最佳实践。",
        "current_path": "/docs/cicd/pipeline.html",
        "output_path": "docs/cicd/pipeline.html",
    },
    "/docs/cicd/sharelib.html": {
        "title": "Jenkins ShareLib",
        "description": "Jenkins Shared Library 是一种复用流水线逻辑的机制，允许在多个 Pipeline 中共享常用的 Step、函数和变量。",
        "current_path": "/docs/cicd/sharelib.html",
        "output_path": "docs/cicd/sharelib.html",
    },
    "/docs/cicd/gitops.html": {
        "title": "GitOps 实践",
        "description": "GitOps 是一种以 Git 为唯一真相来源的运维方法论，通过声明式配置管理基础设施和应用。",
        "current_path": "/docs/cicd/gitops.html",
        "output_path": "docs/cicd/gitops.html",
    },
    "/docs/cicd/devops.html": {
        "title": "DevOps 标准化",
        "description": "DevOps 标准化是将人员、流程、技术工具统一协调的实践，建立可重复、可度量、可改进的交付能力。",
        "current_path": "/docs/cicd/devops.html",
        "output_path": "docs/cicd/devops.html",
    },
}

CONTENT = {

    # ============================================================
    # Jenkins 自动化构建
    # ============================================================
    "/docs/cicd/jenkins.html": """
# Jenkins 自动化构建

Jenkins 是最流行的开源自动化服务器，支持持续集成（CI）和持续交付（CD）。本节涵盖 Jenkins 的安装、配置、流水线编写、插件生态和最佳实践。

## 环境要求

| 组件 | 最低要求 | 推荐配置 |
|------|---------|---------|
| CPU | 2 核 | 4 核以上 |
| 内存 | 2 GB | 8 GB 以上 |
| 磁盘 | 50 GB | 200 GB SSD |
| JDK | OpenJDK 11 | OpenJDK 17 |
| OS | Ubuntu 20.04+ / CentOS 8+ | Ubuntu 22.04 LTS |

## 安装 Jenkins

### APT 安装（Ubuntu/Debian）

```bash
curl -fsSL https://pkg.jenkins.io/debian/jenkins.io-2023.key | sudo tee /usr/share/keyrings/jenkins-keyring.asc > /dev/null
echo deb [signed-by=/usr/share/keyrings/jenkins-keyring.asc] https://pkg.jenkins.io/debian binary/ | sudo tee /etc/apt/sources.list.d/jenkins.list
sudo apt update
sudo apt install openjdk-17-jdk -y
sudo apt install jenkins -y
sudo systemctl enable jenkins
sudo systemctl start jenkins
```

初始化管理员密码：

```bash
sudo cat /var/lib/jenkins/secrets/initialAdminPassword
```

访问 `http://your-server:8080` 完成初始化向导。

### Docker 运行

```bash
docker run -d \\
  --name jenkins \\
  -p 8080:8080 -p 50000:50000 \\
  -v jenkins_home:/var/jenkins_home \\
  -e JAVA_OPTS="-Xmx2g" \\
  jenkins/jenkins:lts
```

## Jenkins 流水线语法

### Declarative Pipeline（声明式）

```groovy
pipeline {
    agent any

    environment {
        REGISTRY = 'registry.example.com'
        APP_NAME  = 'myapp'
    }

    options {
        buildDiscarder(logRotator(numToKeepStr: '30'))
        timeout(time: 1, unit: 'HOURS')
        disableConcurrentBuilds()
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Build') {
            steps {
                sh 'make build'
            }
        }

        stage('Test') {
            steps {
                sh 'make test'
            }
            post {
                always {
                    junit 'target/surefire-reports/*.xml'
                }
            }
        }

        stage('Security Scan') {
            steps {
                sh 'trivy image --exit-code 0 --severity HIGH,CRITICAL ${REGISTRY}/${APP_NAME}:${BRANCH_NAME}'
            }
        }

        stage('Build Image') {
            steps {
                sh '''
                    docker build -t ${REGISTRY}/${APP_NAME}:${BRANCH_NAME} .
                    docker push ${REGISTRY}/${APP_NAME}:${BRANCH_NAME}
                '''
            }
        }

        stage('Deploy to Staging') {
            when { branch 'main' }
            steps {
                sh 'kubectl apply -f k8s/staging/ -n staging'
            }
        }
    }

    post {
        success {
            echo 'Pipeline succeeded!'
        }
        failure {
            echo 'Pipeline failed!'
        }
    }
}
```

### Scripted Pipeline（脚本式）

```groovy
node('docker') {
    stage('Clone') {
        checkout scm
    }

    stage('Build') {
        def image = docker.build("${REGISTRY}/${APP_NAME}:${BUILD_NUMBER}")
    }

    stage('Push') {
        docker.withRegistry('https://registry.example.com', 'docker-hub-credentials') {
            image.push()
        }
    }
}
```

## Jenkinsfile 多分支配置

在 Git 仓库根目录创建 `Jenkinsfile`，Jenkins 自动发现并构建：

```groovy
@Library('shared-library@main') _

pipeline {
    agent { label 'kubernetes' }

    options {
        timestamps()
        timeout(time: 30, unit: 'MINUTES')
    }

    stages {
        stage('CI Checks') {
            parallel {
                stage('Unit Test') {
                    steps {
                        sh 'make test'
                    }
                }
                stage('Lint') {
                    steps {
                        sh 'make lint'
                    }
                }
                stage('Security Audit') {
                    steps {
                        sh 'make security-audit'
                    }
                }
            }
        }

        stage('Build & Push') {
            steps {
                script {
                    def image = buildImage()
                    pushImage(image)
                }
            }
        }

        stage('Deploy') {
            steps {
                sh 'make deploy-${BRANCH_NAME}'
            }
        }
    }

    post {
        always {
            cleanWs()
        }
    }
}
```

## 凭据管理

在 `Manage Jenkins → Credentials` 中配置：

| 类型 | 用途 |
|------|------|
| Username with password | Git 仓库、Docker Registry |
| SSH Username with private key | Git SSH 认证 |
| Secret file | 证书文件、配置文件 |
| Secret text | API Token、环境变量 |

在流水线中使用：

```groovy
pipeline {
    stages {
        stage('Deploy') {
            withCredentials([
                usernamePassword(credentialsId: 'docker-hub', usernameVariable: 'DOCKER_USER', passwordVariable: 'DOCKER_PASS'),
                string(credentialsId: 'kubeconfig', variable: 'KUBECONFIG')
            ]) {
                sh '''
                    echo $DOCKER_PASS | docker login -u $DOCKER_USER --password-stdin
                    kubectl apply -f deployment.yaml
                '''
            }
        }
    }
}
```

## Kubernetes 动态 Agent

配置 Kubernetes Pod Template 作为动态 Agent：

```groovy
pipeline {
    agent {
        kubernetes {
            label 'jenkins-agent'
            defaultContainer 'jnlp'
            yaml '''
apiVersion: v1
kind: Pod
metadata:
  name: jenkins-agent
spec:
  containers:
  - name: builder
    image: maven:3.9-eclipse-temurin-17
    command: [sleep]
    args: [infinity]
    resources:
      requests:
        cpu: "1"
        memory: "2Gi"
      limits:
        cpu: "2"
        memory: "4Gi"
  - name: docker
    image: docker:24-dind
    securityContext:
      privileged: true
    volumeMounts:
    - name: docker-socket
      mountPath: /var/run/docker.sock
  volumes:
  - name: docker-socket
    hostPath:
      path: /var/run/docker.sock
'''
        }
    }
    stages {
        stage('Build') {
            steps {
                container('builder') {
                    sh 'mvn clean package -DskipTests'
                }
            }
        }
        stage('Docker Build') {
            steps {
                container('docker') {
                    sh 'docker build -t myapp:${BUILD_NUMBER} .'
                }
            }
        }
    }
}
```

## 常用插件推荐

| 插件名称 | 功能 |
|---------|------|
| Pipeline | 流水线支持 |
| Kubernetes | Kubernetes 动态 Agent |
| Git | Git 版本控制 |
| Docker | Docker 构建支持 |
| JUnit | 测试报告 |
| Blue Ocean | 现代化流水线视图 |
| Slack Notification | Slack 通知 |
| Pipeline: Stage View | 阶段视图 |
| Configuration as Code | 配置即代码 |
| Role-based Authorization Strategy | 基于角色的权限 |

## Blue Ocean 可视化流水线

安装 Blue Ocean 插件后，访问 `http://your-jenkins/blue` 可获得现代化的流水线可视化界面，支持图形化编辑器和实时的流水线执行视图。

## 故障排除

### 常见问题

**Jenkins 启动失败**：检查端口占用 `netstat -tlnp | grep 8080`，确保 JDK 版本兼容。

**Agent 连接不上**：检查 JNLP 端口 50000 是否开放，验证 Agent 密钥。

**权限不足**：在 `Configure Global Security` 中设置合适的授权策略。

**流水线卡住**：检查超时设置，查看 `system log` 是否有死锁或资源耗尽。

```bash
# 查看 Jenkins 日志
sudo journalctl -u jenkins -f

# 重启 Jenkins
sudo systemctl restart jenkins

# 清除缓存
sudo rm -rf /var/lib/jenkins/cache/
sudo systemctl restart jenkins
```

## 性能优化

- **并行阶段**：使用 `parallel` 块加速构建
- **增量构建**：配置 Gradle/Maven 增量构建
- **Agent 池化**：使用 Kubernetes 动态创建/销毁 Agent
- **缓存优化**：挂载 Maven/npm 本地仓库
- **只读 Agent**：使用标签隔离不同类型的构建任务

## 备份策略

```bash
# 备份 JENKINS_HOME
tar -czf jenkins-backup-$(date +%Y%m%d).tar.gz /var/lib/jenkins

# 备份配置（推荐使用 Configuration as Code）
jenkins-cli get-config > jenkins-config.xml
```

## 下一步

- [ArgoCD GitOps 部署](/docs/cicd/argocd.html) — 了解 GitOps 持续部署
- [Tekton 流水线](/docs/cicd/tekton.html) — 云原生流水线框架
- [Jenkins ShareLib](/docs/cicd/sharelib.html) — 共享库复用流水线逻辑
""",

    # ============================================================
    # ArgoCD GitOps 部署
    # ============================================================
    "/docs/cicd/argocd.html": """
# ArgoCD GitOps 部署

ArgoCD 是声明式的、GitOps 持续交付工具，用于在 Kubernetes 集群中自动部署应用程序。它通过监听 Git 仓库中的声明式配置文件，自动将集群状态同步到期望状态。

## 核心概念

| 概念 | 说明 |
|------|------|
| Application | ArgoCD 管理的应用，指向 Git 仓库和集群目标 |
| ApplicationSet | 批量创建 Application，支持跨集群、多环境 |
| Project | 隔离资源，控制 Application 的部署范围 |
| Sync Policy | 同步策略：手动、自动、半自动 |
| Health Check | 健康检查，评估 Kubernetes 资源状态 |
| Rollback | 一键回滚到 Git 仓库中的任意版本 |

## 安装 ArgoCD

### 使用 kubectl 安装

```bash
# 创建命名空间
kubectl create namespace argocd

# 安装 ArgoCD（含 CRD）
kubectl apply -n argocd -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml

# 安装 HA 版本（生产环境推荐）
kubectl apply -n argocd -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/ha/install.yaml
```

### 使用 Helm 安装

```bash
helm repo add argo https://argoproj.github.io/argo-helm
helm repo update

helm install argocd argo/argo-cd \\
  --namespace argocd \\
  --create-namespace \\
  --set server.service.type=LoadBalancer \\
  --values values-production.yaml
```

## 访问 ArgoCD UI

```bash
# 获取初始密码
kubectl -n argocd get secret argocd-initial-admin-secret \\
  -o jsonpath="{.data.password}" | base64 -d

# 端口转发（开发环境）
kubectl port-forward svc/argocd-server -n argocd 8080:443

# CLI 登录
argocd login localhost:8080 --username admin --password <password>
```

## 创建 Application

### 方式一：UI 创建

1. 打开 ArgoCD UI → **+ New App**
2. 填写 Application 名称和项目
3. 配置 Git 仓库 URL
4. 设置目标集群和命名空间
5. 配置同步策略和健康检查

### 方式二：CLI 创建

```bash
argocd app create myapp \\
  --repo https://github.com/example/k8s-manifests.git \\
  --path ./myapp \\
  --dest-server https://kubernetes.default.svc \\
  --dest-namespace production \\
  --sync-policy automated \\
  --self-heal \\
  --auto-prune
```

### 方式三：声明式 YAML

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: myapp
  namespace: argocd
  finalizers:
    - resources-finalizer.argocd.argoproj.io
spec:
  project: default
  source:
    repoURL: https://github.com/example/k8s-manifests.git
    targetRevision: HEAD
    path: ./myapp
  destination:
    server: https://kubernetes.default.svc
    namespace: production
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
      allowEmpty: false
    syncOptions:
      - CreateNamespace=true
      - PrunePropagationPolicy=foreground
      - PruneLast=true
    retry:
      limit: 5
      backoff:
        duration: 5s
        factor: 2
        maxDuration: 3m
  ignoreDifferences:
    - group: apps
      kind: Deployment
      jsonPointers:
        - /spec/replicas
  revisionHistoryLimit: 10
```

## ApplicationSet 批量部署

跨多集群、多环境批量创建 Application：

```yaml
apiVersion: argoproj.io/v1alpha1
kind: ApplicationSet
metadata:
  name: myapp-multicluster
  namespace: argocd
spec:
  generators:
    - matrix:
        generators:
          - clusters:
              selector:
                matchLabels:
                  environment: production
          - git:
              repoURL: https://github.com/example/k8s-config.git
              revision: HEAD
              directories:
                - path: environments/*
  template:
    metadata:
      name: 'myapp-{{name}}'
    spec:
      project: default
      source:
        repoURL: https://github.com/example/k8s-manifests.git
        path: './myapp'
        helm:
          valueFiles:
            - values-{{name}}.yaml
      destination:
        server: '{{server}}'
        namespace: myapp
      syncPolicy:
        automated:
          prune: true
          selfHeal: true
```

## Rollout 金丝雀发布

集成 Argo Rollouts 实现金丝雀发布、蓝绿部署：

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Rollout
metadata:
  name: myapp
spec:
  replicas: 3
  strategy:
    canary:
      analysis:
        templates:
          - templateName: success-rate
        args:
          - name: service-name
            value: myapp-canary
      canaryService: myapp-canary
      stableService: myapp-stable
      trafficRouting:
        nginx:
          stableIngress: myapp-ingress
          additionalIngressAnnotations:
            canary-by-header: X-Canary
      steps:
        - setWeight: 5
        - pause: {duration: 10m}
        - setWeight: 20
        - pause: {duration: 10m}
        - setWeight: 50
        - pause: {duration: 10m}
        - setWeight: 80
        - pause: {duration: 5m}
        - setWeight: 100
  selector:
    matchLabels:
      app: myapp
  template:
    metadata:
      labels:
        app: myapp
    spec:
      containers:
        - name: myapp
          image: myapp:latest
          resources:
            requests:
              cpu: "100m"
              memory: "128Mi"
```

## Webhook 集成

配置 Git Webhook 触发自动同步：

```bash
# 获取 ArgoCD Webhook Secret
argocd admin settings generateSpec argocd-secret \\
  --kubeconfig ~/.kube/config \\
  --auth-token-name auth-token \\
  --auth-token \\
  > webhook-secret.yaml

# 在 GitHub/GitLab 配置 Webhook
# Payload URL: https://argocd.example.com/api/webhook
# Secret: <your-webhook-secret>
```

## SSO 集成（Dex + LDAP）

```yaml
# argocd-cm ConfigMap
data:
  url: https://argocd.example.com
  dex.config: |
    connectors:
      - type: ldap
        id: ldap
        name: LDAP
        config:
          host: ldap.example.com:636
          insecure: false
          bindDN: cn=admin,dc=example,dc=com
          bindPW: <admin-password>
          userSearch:
            baseDN: ou=users,dc=example,dc=com
            filter: (objectClass=person)
            username: uid
            idAttr: uid
            emailAttr: mail
            nameAttr: givenName
          groupSearch:
            baseDN: ou=groups,dc=example,dc=com
            filter: (objectClass=groupOfNames)
            userAttr: member
            groupAttr: cn
            nameAttr: cn
```

## 配置管理

### 应用级别 Sync Wave

控制资源同步顺序：

```yaml
# deployment.yaml (wave 0)
apiVersion: apps/v1
kind: Deployment
metadata:
  annotations:
    argocd.argoproj.io/sync-wave: "0"
spec:
  ...

# service.yaml (wave 1)
apiVersion: v1
kind: Service
metadata:
  annotations:
    argocd.argoproj.io/sync-wave: "1"
spec:
  ...

# ingress.yaml (wave 2)
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  annotations:
    argocd.argoproj.io/sync-wave: "2"
spec:
  ...
```

### 资源修剪策略

```bash
# 手动修剪已删除的资源
argocd app sync myapp --prune

# 强制同步（覆盖集群状态）
argocd app sync myapp --force
```

## 监控与告警

### Prometheus Metrics

```yaml
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: argocd-monitor
  namespace: argocd
spec:
  selector:
    matchLabels:
      app.kubernetes.io/name: argocd-metrics
  endpoints:
    - port: metrics
```

### ArgoCD Notifications + Slack

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: argocd-notifications-cm
data:
  service.slack: |
    apiURL: https://slack.com/api/chat.postMessage
    token: $slack-token
  trigger.on-sync-succeeded: |
    - when: status.operationState.phase == 'Succeeded'
      oncePer: status.operationState.syncResult.revision
      send:
        - app-sync-succeeded
  template.app-sync-succeeded: |
    message: |
      ✅ App {{.app.metadata.name}} synced successfully
      Revision: {{.app.status.operationState.syncResult.revision}}
```

## 故障排除

```bash
# 查看 Application 同步状态
argocd app get myapp

# 列出所有 Application
argocd app list

# 查看资源差异
argocd app diff myapp

# 手动同步
argocd app sync myapp

# 卸载 Application（保留集群资源）
argocd app delete myapp --cascade=false

# 查看 ArgoCD Server 日志
kubectl logs -n argocd deployment/argocd-server -f
kubectl logs -n argocd statefulset/argocd-application-controller -f
```

## 最佳实践

- **Git 作为唯一真相来源**：所有 Kubernetes 资源声明必须存在于 Git 中
- **分支策略**：使用 `main` 作为稳定分支，功能分支用于预览
- **蓝绿部署**：使用 Argo Rollouts 实现零 downtime 部署
- **多环境管理**：使用 `values-{env}.yaml` 管理不同环境配置
- **Resource Hooks**：使用 PreSync、Sync、PostSync Hook 执行数据库迁移
- **App of Apps**：使用顶层 Application 管理子 Application，实现分层治理

## 下一步

- [GitOps 实践](/docs/cicd/gitops.html) — GitOps 核心原则和流程
- [Pipeline 设计与规范](/docs/cicd/pipeline.html) — 流水线设计模式
- [AWS EKS 集群](/docs/cicd/eks.html) — 在 EKS 上部署 ArgoCD
""",

    # ============================================================
    # GitLab CI/CD
    # ============================================================
    "/docs/cicd/gitlab.html": """
# GitLab CI/CD

GitLab CI/CD 是 GitLab 内置的持续集成和持续交付功能，通过 `.gitlab-ci.yml` 文件定义流水线，支持 Docker、Kubernetes、云原生构建和部署。

## 核心概念

| 概念 | 说明 |
|------|------|
| Pipeline | 完整的 CI/CD 流水线，包含多个 Stage |
| Stage | 阶段，多个 Job 可以在同一阶段并行执行 |
| Job | 具体任务，如编译、测试、部署 |
| Runner | 执行 Job 的代理，支持共享和专用 |
| Artifact | 构建产物，在 Job 之间传递 |
| Cache | 缓存，用于加速重复构建 |
| Environment | 环境，追踪部署历史 |

## 基础配置

### `.gitlab-ci.yml` 基础结构

```yaml
stages:
  - build
  - test
  - deploy

variables:
  DOCKER_DRIVER: overlay2
  DOCKER_TLS_CERTDIR: ""

before_script:
  - echo "Before script"

after_script:
  - echo "After script"

build:
  stage: build
  image: maven:3.9-eclipse-temurin-17
  script:
    - mvn clean package -DskipTests
  artifacts:
    paths:
      - target/*.jar
    expire_in: 1 hour
  tags:
    - docker

test:unit:
  stage: test
  image: maven:3.9-eclipse-temurin-17
  script:
    - mvn test
  coverage: '/Total:.*?([0-9]{1,3})%/'
  artifacts:
    reports:
      junit: target/surefire-reports/*.xml
    paths:
      - target/surefire-reports/
    expire_in: 1 day
  tags:
    - docker

test:integration:
  stage: test
  image: maven:3.9-eclipse-temurin-17
  services:
    - postgres:15
    - redis:7
  script:
    - mvn verify -Pintegration-tests
  tags:
    - docker

deploy:staging:
  stage: deploy
  only:
    - main
  environment:
    name: staging
    url: https://staging.example.com
    on_stop: stop:staging
  script:
    - kubectl config use-context staging
    - kubectl apply -f k8s/staging/
  tags:
    - kubernetes

stop:staging:
  stage: deploy
  environment:
    name: staging
    action: stop
  script:
    - kubectl config use-context staging
    - kubectl delete -f k8s/staging/
  tags:
    - kubernetes
  when: manual
```

## Docker 镜像构建

```yaml
variables:
  IMAGE_TAG: $CI_REGISTRY_IMAGE:$CI_COMMIT_SHA

build:docker:
  stage: build
  image: docker:24-dind
  services:
    - docker:24-dind
  before_script:
    - docker login -u $CI_REGISTRY_USER -p $CI_REGISTRY_PASSWORD $CI_REGISTRY
  script:
    - docker build -t $IMAGE_TAG .
    - docker push $IMAGE_TAG
  after_script:
    - docker logout $CI_REGISTRY
  tags:
    - docker
  artifacts:
    reports:
      trivy: trivy-report.json
  only:
    - main
    - tags
```

## 多分支策略

```yaml
stages:
  - build
  - test
  - deploy

# MR 合并请求流水线
merge_request:
  stage: build
  image: node:20-alpine
  script:
    - npm ci
    - npm run build
    - npm run test
  only:
    - merge_requests
  rules:
    - if: $CI_MERGE_REQUEST_ID

# 主分支生产部署
deploy:production:
  stage: deploy
  script:
    - echo "Deploying to production"
  environment:
    name: production
    url: https://example.com
  only:
    - main
  when: manual
  rules:
    - if: $CI_COMMIT_BRANCH == "main"

# 标签发布
release:
  stage: release
  image: ubuntu:22.04
  before_script:
    - apt-get update && apt-get install -y curl
  script:
    - |
      curl --request POST \\
        --header "PRIVATE-TOKEN: $GITLAB_TOKEN" \\
        --data "tag_name=$CI_COMMIT_TAG" \\
        --data "description=Release $CI_COMMIT_TAG" \\
        "${CI_API_V4_URL}/projects/${CI_PROJECT_ID}/releases"
  only:
    - tags
  rules:
    - if: $CI_COMMIT_TAG
```

## Kubernetes 部署

```yaml
deploy:kubernetes:
  stage: deploy
  image: bitnami/kubectl:latest
  services:
    - docker:24-dind
  before_script:
    - kubectl config use-context $KUBECTL_CONTEXT
    - echo $KUBE_CERT | base64 -d > /tmp/ca.crt
  script:
    - kubectl set image deployment/myapp myapp=$CI_REGISTRY_IMAGE:$CI_COMMIT_SHA
    - kubectl rollout status deployment/myapp
  environment:
    name: production
    url: https://myapp.example.com
    kubernetes:
      namespace: production
  only:
    - main
  rules:
    - if: $CI_COMMIT_BRANCH == "main"
```

## 依赖缓存

```yaml
cache:
  key: ${CI_COMMIT_REF_SLUG}
  paths:
    - .m2/repository
    - node_modules/
    - .npm/

maven:build:
  stage: build
  image: maven:3.9-eclipse-temurin-17
  cache:
    key: maven-${CI_COMMIT_REF_SLUG}
    paths:
      - .m2/repository
    policy: pull-push
  script:
    - mvn clean package

npm:build:
  stage: build
  image: node:20-alpine
  script:
    - npm ci
    - npm run build
  cache:
    key: npm-${CI_COMMIT_REF_SLUG}
    paths:
      - node_modules/
    policy: pull-push
```

## Matrix Jobs（矩阵构建）

```yaml
build:matrix:
  stage: build
  image: docker:24-dind
  services:
    - docker:24-dind
  parallel:
    matrix:
      - SERVICE: api
        VERSION: v1
      - SERVICE: api
        VERSION: v2
      - SERVICE: web
        VERSION: v1
      - SERVICE: web
        VERSION: v2
  script:
    - docker build -t myapp/${SERVICE}:${VERSION} .
    - docker push myapp/${SERVICE}:${VERSION}
```

## GitLab Runner 配置

### Docker Executor

```toml
[[runners]]
  name = "docker-runner"
  url = "https://gitlab.example.com"
  token = "<runner-token>"
  executor = "docker"
  [runners.cache]
    MaxUploadedArchiveSize = 104857600
  [runners.docker]
    tls_verify = false
    image = "docker:24-dind"
    privileged = true
    disable_cache = false
    volumes = ["/cache", "/certs/client"]
    shm_size = 0
```

### Kubernetes Executor

```yaml
# gitlab-runner-config.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: gitlab-runner-config
data:
  config.toml: |
    [[runners]]
      name = "kubernetes-runner"
      url = "https://gitlab.example.com"
      token = "<runner-token>"
      executor = "kubernetes"
      [runners.kubernetes]
        namespace = "gitlab-ci"
        image = "ubuntu:22.04"
        privileged = false
        cpu_limit = "2"
        memory_limit = "4Gi"
        cpu_request = "1"
        memory_request = "2Gi"
        service_cpu_limit = "1"
        service_memory_limit = "1Gi"
        helper_cpu_limit = "500m"
        helper_memory_limit = "256Mi"
        [runners.kubernetes.pull_policy]
          policy = "if-not-present"
```

## 高级特性

### DAG 调度（跳过 Stage）

```yaml
stages:
  - build
  - test
  - deploy

# 使用 needs 跳过空 Stage，实现 DAG 调度
build:
  stage: build
  script: make build

test:unit:
  stage: test
  needs: [build]
  script: make test:unit

test:integration:
  stage: test
  needs: [build]
  script: make test:integration

deploy:
  stage: deploy
  needs: [test:unit, test:integration]
  script: make deploy
```

### 父子流水线

```yaml
# .gitlab-ci.yml（父流水线）
trigger:child:
  stage: build
  trigger:
    include:
      - local: pipelines/child-pipeline.yml
    strategy: depend
```

### CI/CD Variable 权限级别

| 变量类型 | 说明 | 用途示例 |
|---------|------|---------|
| Unprotected | 无分支限制 | Docker Registry |
| Protected | 仅保护分支可用 | 生产环境密钥 |
| Masked | 输出中隐藏值 | 密码、Token |

## 故障排除

```bash
# 本地调试流水线
gitlab-runner exec docker --docker-privileged build

# 查看 Runner 日志
sudo journalctl -u gitlab-runner -f

# 重新注册 Runner
gitlab-runner register \\
  --url https://gitlab.example.com \\
  --token <token> \\
  --description "docker-runner" \\
  --executor docker \\
  --docker-image "docker:24-dind"
```

## 最佳实践

- **流水线模块化**：使用 `include` 引用共享 CI 配置
- **增量测试**：优先执行快速单元测试，缓慢集成测试后置
- **构建缓存**：充分利用 Maven/npm 本地仓库加速构建
- **并行执行**：使用 `parallel:matrix` 或 `needs` 实现并行
- **产物清理**：设置合理的 `expire_in`，避免存储浪费
- **Secret 管理**：使用 GitLab CI/CD Variable，不在代码中硬编码

## 下一步

- [Tekton 流水线](/docs/cicd/tekton.html) — 云原生流水线框架
- [Jenkins ShareLib](/docs/cicd/sharelib.html) — 共享库复用流水线逻辑
- [DevOps 标准化](/docs/cicd/devops.html) — CI/CD 成熟度模型
""",

    # ============================================================
    # Tekton 流水线
    # ============================================================
    "/docs/cicd/tekton.html": """
# Tekton 流水线

Tekton 是一款云原生的 CI/CD 框架，原名 Knative Build，现为 CDF（持续交付基金会）顶级项目。Tekton 以 Kubernetes Custom Resources（CRD）形式存在，充分利用 Kubernetes 的声明式和扩展能力。

## 核心概念

| 资源 | 说明 |
|------|------|
| Task | 单个构建/操作步骤，可组合成 Pipeline |
| TaskRun | Task 的运行时实例 |
| Pipeline | 多个 Task 的编排，支持 DAG 和并行 |
| PipelineRun | Pipeline 的运行时实例 |
| PipelineResource | 输入输出资源（Git、Image、Cluster 等） |
| Workspace | 共享存储，Task 之间传递数据 |
| Step | Task 中的具体命令 |
| Sidecar | Task 中的辅助容器 |

## 安装 Tekton

### 使用 kubectl 安装

```bash
# 安装 Tekton Pipelines
kubectl apply -f https://storage.googleapis.com/tekton-releases/pipeline/latest/release.yaml

# 验证安装
kubectl get pods -n tekton-pipelines
```

### 使用 Helm 安装

```bash
helm repo add Tekton https://春风化雨.github.io/tekton-helm-chart
helm repo update

helm install tekton tekton/pipelines \\
  --namespace tekton-pipelines \\
  --create-namespace \\
  --set pipeline.rerun_approval_mode=enabled
```

## Task 定义

### 基础 Task

```yaml
apiVersion: tekton.dev/v1beta1
kind: Task
metadata:
  name: hello-world
spec:
  steps:
    - name: greet
      image: ubuntu:22.04
      command:
        - echo
      args:
        - "Hello, World!"
```

### 带参数的 Task

```yaml
apiVersion: tekton.dev/v1beta1
kind: Task
metadata:
  name: build-app
spec:
  params:
    - name: image
      type: string
      description: "Docker image to build"
    - name: context
      type: string
      default: .
  steps:
    - name: build
      image: docker:24
      env:
        - name: DOCKER_TLS_CERTDIR
          value: ""
      command:
        - /bin/sh
      args:
        - -c
        - |
          docker build -t $(params.image) $(params.context)
    - name: push
      image: docker:24
      env:
        - name: DOCKER_TLS_CERTDIR
          value: ""
      command:
        - /bin/sh
      args:
        - -c
        - |
          docker push $(params.image)
```

### 使用 Workspace

```yaml
apiVersion: tekton.dev/v1beta1
kind: Task
metadata:
  name: compile
spec:
  params:
    - name: maven-home
      type: string
      default: /usr/share/maven
  workspaces:
    - name: source
      description: Git clone source code
    - name: maven-cache
      description: Maven local repository
  steps:
    - name: mvn-compile
      image: maven:3.9-eclipse-temurin-17
      env:
        - name: MAVEN_OPTS
          value: -Dmaven.repo.local=/workspace/maven-cache
      command:
        - /usr/bin/mvn
      args:
        - -f
        - /workspace/source/pom.xml
        - clean
        - compile
      workingDir: /workspace/source
      volumeMounts:
        - name: maven-cache
          mountPath: /workspace/maven-cache
  volumes:
    - name: maven-cache
      emptyDir: {}
```

## Pipeline 定义

### 带 DAG 的 Pipeline

```yaml
apiVersion: tekton.dev/v1beta1
kind: Pipeline
metadata:
  name: app-pipeline
spec:
  params:
    - name: image
      type: string
    - name: branch
      type: string
      default: main
  workspaces:
    - name: shared-data
  tasks:
    - name: fetch-repository
      taskRef:
        name: git-clone
      params:
        - name: url
          value: https://github.com/example/app.git
        - name: revision
          value: $(params.branch)
        - name: deleteExisting
          value: "true"
      workspaces:
        - name: output
          workspace: shared-data

    - name: build
      taskRef:
        name: build-image
      params:
        - name: image
          value: $(params.image)
      runAfter:
        - fetch-repository
      workspaces:
        - name: source
          workspace: shared-data

    - name: test
      taskRef:
        name: run-tests
      runAfter:
        - build
      workspaces:
        - name: source
          workspace: shared-data

    - name: deploy
      taskRef:
        name: deploy-k8s
      params:
        - name: image
          value: $(params.image)
      runAfter:
        - test
```

## TaskRun 和 PipelineRun

### 手动执行 TaskRun

```yaml
apiVersion: tekton.dev/v1beta1
kind: TaskRun
metadata:
  name: hello-world-run
spec:
  taskRef:
    name: hello-world
```

### 执行 PipelineRun

```yaml
apiVersion: tekton.dev/v1beta1
kind: PipelineRun
metadata:
  name: app-pipeline-run
spec:
  pipelineRef:
    name: app-pipeline
  params:
    - name: image
      value: registry.example.com/myapp:v1.0.0
    - name: branch
      value: main
  workspaces:
    - name: shared-data
      persistentVolumeClaim:
        claimName: shared-pvc
        readOnly: false
  serviceAccountName: tekton-robot
```

### 带有 subpath 的 PipelineRun

```yaml
apiVersion: tekton.dev/v1beta1
kind: PipelineRun
metadata:
  name: app-pipeline-run
spec:
  pipelineRef:
    name: app-pipeline
  params:
    - name: image
      value: registry.example.com/myapp:v1.0.0
  workspaces:
    - name: shared-data
      volumeClaimTemplate:
        spec:
          accessModes:
            - ReadWriteOnce
          resources:
            requests:
              storage: 1Gi
```

## Git Clone Task（ Tekton Catalog）

```yaml
apiVersion: tekton.dev/v1beta1
kind: Task
metadata:
  name: git-clone
spec:
  params:
    - name: url
      type: string
    - name: revision
      type: string
      default: main
    - name: deleteExisting
      type: string
      default: "false"
    - name: depth
      type: string
      default: "1"
  results:
    - name: commit
      description: The commit SHA
    - name: url
      description: The repository URL
  workspaces:
    - name: output
      description: The git repo will be cloned here
  steps:
    - name: clone
      image: alpine/git:v2.36.0
      script: |
        #!/bin/sh
        set -e

        cp -r $(workspaces.output.path) /workspace/source

        cd /workspace/source

        if [ "$(params.deleteExisting)" = "true" ]; then
          rm -rf .git
        fi

        git clone -o origin -b $(params.revision) --depth $(params.depth) $(params.url) .

        GIT_COMMIT_SHA=$(git rev-parse HEAD)
        echo -n "$GIT_COMMIT_SHA" > $(results.commit.path)
        echo -n "$(params.url)" > $(results.url.path)
```

## Triggers（事件驱动）

### TriggerTemplate

```yaml
apiVersion: triggers.tekton.dev/v1beta1
kind: TriggerTemplate
metadata:
  name: app-template
spec:
  resourcetemplates:
    - apiVersion: tekton.dev/v1beta1
      kind: PipelineRun
      metadata:
        generateName: app-pipeline-run-
      spec:
        pipelineRef:
          name: app-pipeline
        params:
          - name: image
            value: registry.example.com/myapp:$(tt.params.tag)
        workspaces:
          - name: shared-data
            persistentVolumeClaim:
              claimName: shared-pvc
```

### TriggerBinding

```yaml
apiVersion: triggers.tekton.dev/v1beta1
kind: TriggerBinding
metadata:
  name: app-binding
spec:
  params:
    - name: tag
      value: $(body.tag)
    - name: branch
      value: $(body.ref)
```

### EventListener

```yaml
apiVersion: triggers.tekton.dev/v1beta1
kind: EventListener
metadata:
  name: app-listener
spec:
  serviceAccountName: tekton-triggers
  triggers:
    - name: app-trigger
      interceptors:
        - ref:
            name: github
          params:
            - name: secretRef
              value: webhook-secret
        - ref:
            name: cel
          params:
            - name: filter
              value: body.tag != ""
      bindings:
        - ref: app-binding
      template:
        ref: app-template
```

## Dashboard 安装

```bash
kubectl apply -f https://storage.googleapis.com/tekton-releases/dashboard/latest/tekton-dashboard-release.yaml

# 访问 Dashboard
kubectl port-forward -n tekton-pipelines svc/tekton-dashboard 9097:9097
```

## 与 ArgoCD 集成

使用 Tekton 作为 CI，ArgoCD 作为 CD：

```yaml
# Tekton Task: 构建镜像
apiVersion: tekton.dev/v1beta1
kind: Task
metadata:
  name: build-push-image
spec:
  params:
    - name: image
      type: string
  steps:
    - name: build
      image: docker:24
      env:
        - name: DOCKER_TLS_CERTDIR
          value: ""
      script: |
        docker build -t $(params.image) .
    - name: push
      image: docker:24
      env:
        - name: DOCKER_TLS_CERTDIR
          value: ""
      script: |
        docker push $(params.image)

# ArgoCD Application: 监听镜像 Tag 变化
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: myapp
spec:
  source:
    repoURL: https://github.com/example/k8s-manifests.git
    targetRevision: HEAD
  syncPolicy:
    automated:
      selfHeal: true
```

## 最佳实践

- **Task 原子化**：每个 Task 只做一件事，便于复用
- **使用 Workspace 共享数据**：避免复制 artifact
- **声明式参数**：Pipeline 参数化，提高灵活性
- **Results 记录元数据**：记录 commit SHA、镜像 digest 等
- **Triggers 实现 GitOps**：事件驱动触发流水线
- **RBAC 隔离**：为不同组件配置最小权限 ServiceAccount

## 下一步

- [Pipeline 设计与规范](/docs/cicd/pipeline.html) — 流水线设计模式
- [ArgoCD GitOps 部署](/docs/cicd/argocd.html) — GitOps 持续交付
- [AWS EKS 集群](/docs/cicd/eks.html) — 在 EKS 运行 Tekton
""",

    # ============================================================
    # AWS EKS 集群
    # ============================================================
    "/docs/cicd/eks.html": """
# AWS EKS 集群

Amazon Elastic Kubernetes Service（EKS）是托管的 Kubernetes 服务，提供高可用、安全的 Kubernetes 控制面，与 AWS 生态深度集成（IAM、VPC、ALB、EFS、S3 等）。

## EKS 集群架构

```
┌─────────────────────────────────────────────────────────┐
│                    AWS Region                            │
│  ┌───────────────────────────────────────────────────┐  │
│  │              Managed Control Plane                 │  │
│  │  ├── API Server (Multi-AZ)                        │  │
│  │  ├── etcd (Multi-AZ)                               │  │
│  │  └── Scheduler / Controller Manager               │  │
│  └───────────────────────────────────────────────────┘  │
│                                                          │
│  ┌───────────────────────────────────────────────────┐  │
│  │              VPC (10.0.0.0/16)                     │  │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐        │  │
│  │  │Public Subnet│ │Public Subnet│ │Public Subnet│  │  │
│  │  │ az1      │  │ az2      │  │ az3      │        │  │
│  │  └──────────┘  └──────────┘  └──────────┘        │  │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐        │  │
│  │  │Private Sub│  │Private Sub│  │Private Sub│     │  │
│  │  │ az1      │  │ az2      │  │ az3      │        │  │
│  │  │NodeGroup │  │NodeGroup │  │NodeGroup │        │  │
│  │  └──────────┘  └──────────┘  └──────────┘        │  │
│  └───────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
```

## 创建 EKS 集群

### 使用 eksctl 创建

```bash
# 安装 eksctl
curl --location "https://github.com/weaveworks/eksctl/releases/latest/download/eksctl_$(uname -s)_amd64.tar.gz" | tar xz -C /tmp
sudo mv /tmp/eksctl /usr/local/bin

# 创建集群
eksctl create cluster \\
  --name my-cluster \\
  --region ap-northeast-1 \\
  --version 1.29 \\
  --nodegroup-name standard-workers \\
  --node-type t3.medium \\
  --nodes 3 \\
  --nodes-min 1 \\
  --nodes-max 10 \\
  --managed \\
  --with-oidc \\
  --ssh-public-key ~/.ssh/id_rsa.pub \\
  --vpc-nat-mode HighlyAvailable \\
  --alb-ingress-access
```

### 使用 Terraform 创建

```hcl
module "eks" {
  source  = "terraform-aws-modules/eks/aws"
  version = "~> 19.0"

  cluster_name    = "my-cluster"
  cluster_version = "1.29"

  vpc_id                   = module.vpc.vpc_id
  subnet_ids               = module.vpc.private_subnets
  control_plane_subnet_ids = module.vpc.public_subnets

  eks_managed_node_groups = {
    standard = {
      min_size       = 1
      max_size       = 10
      desired_size   = 3
      instance_types = ["t3.medium"]

      labels = {
        environment = "production"
        team        = "platform"
      }
    }
  }

  enable_ClusterTags = true

  cluster_addons = {
    coredns                = {}
    kube-proxy             = {}
    vpc-cni                = {}
    aws-ebs-csi-driver     = {}
  }

  enable_irsa = true
}
```

## Node Group 配置

### 托管节点组（Managed Node Group）

```yaml
apiVersion: eksctl.io/v1alpha5
kind: ClusterConfig
metadata:
  name: my-cluster
  region: ap-northeast-1
managedNodeGroups:
  - name: compute-optimized
    instanceType: c6i.xlarge
    desiredCapacity: 2
    minSize: 1
    maxSize: 5
    volumeSize: 100
    volumeType: gp3
    labels:
      workload-type: compute
    tags:
      Environment: production
    spotOptions:
      enabled: true
      maxPrice: 0.12
  - name: memory-optimized
    instanceType: r6i.xlarge
    desiredCapacity: 2
    minSize: 1
    maxSize: 3
    labels:
      workload-type: memory
```

### Fargate Profile

```yaml
apiVersion: eksctl.io/v1alpha5
kind: ClusterConfig
metadata:
  name: my-cluster
  region: ap-northeast-1
fargateProfiles:
  - name: default
    selectors:
      - namespace: default
      - namespace: production
        labels:
          env: production
  - name: monitoring
    selectors:
      - namespace: monitoring
```

## IAM IRSA（服务账户角色）

为 Pod 分配 IAM 角色，实现细粒度权限控制：

```bash
# 创建 IAM Service Account
eksctl create iamserviceaccount \\
  --name my-app \\
  --namespace default \\
  --cluster my-cluster \\
  --attach-policy-arn arn:aws:iam::123456789:policy/my-app-policy \\
  --approve
```

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: my-app
  namespace: default
  annotations:
    eks.amazonaws.com/role-arn: arn:aws:iam::123456789:role/my-app-role
```

## AWS Load Balancer Controller

### 安装 ALB Ingress Controller

```bash
# 添加 IAM 策略
aws iam create-policy \\
  --policy-name AWSLoadBalancerController \\
  --policy-document file://iam_policy.json

# 创建 Service Account
eksctl create iamserviceaccount \\
  --cluster=my-cluster \\
  --namespace=kube-system \\
  --name=aws-load-balancer-controller \\
  --attach-policy-arn=arn:aws:iam::123456789:policy/AWSLoadBalancerController \\
  --approve

# 安装 Helm Chart
helm repo add eks https://aws.github.io/eks-charts
helm install aws-load-balancer-controller eks/aws-load-balancer-controller \\
  -n kube-system \\
  --set clusterName=my-cluster \\
  --set serviceAccount.create=false \\
  --set serviceAccount.name=aws-load-balancer-controller
```

### ALB Ingress 配置

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: myapp-ingress
  annotations:
    kubernetes.io/ingress.class: alb
    alb.ingress.kubernetes.io/scheme: internet-facing
    alb.ingress.kubernetes.io/target-type: ip
    alb.ingress.kubernetes.io/healthcheck-path: /health
    alb.ingress.kubernetes.io/success-codes: "200-299"
    alb.ingress.kubernetes.io/certificate-arn: arn:aws:acm:region:123456789:certificate/cert-id
    alb.ingress.kubernetes.io/ssl-redirect: "443"
spec:
  rules:
    - host: myapp.example.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: myapp-service
                port:
                  number: 80
```

## EBS CSI Driver（持久化存储）

```bash
# 安装 EBS CSI Driver
eksctl create addon \\
  --name aws-ebs-csi-driver \\
  --cluster my-cluster \\
  --region ap-northeast-1

# 创建 StorageClass
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: gp3
provisioner: ebs.csi.aws.com
parameters:
  type: gp3
  encrypted: "true"
  kmsKeyId: arn:aws:kms:region:123456789:key/key-id
volumeBindingMode: WaitForFirstConsumer
allowVolumeExpansion: true
```

## EFS CSI Driver（共享存储）

```bash
# 创建 EFS
aws efs create-file-system \\
  --throughput-mode bursting \\
  --encrypted \\
  --region ap-northeast-1

# 安装 EFS CSI Driver
helm install aws-efs-csi-driver aws-efs-csi-driver/aws-efs-csi-driver \\
  --namespace kube-system

# 创建 PersistentVolume
apiVersion: v1
kind: PersistentVolume
metadata:
  name: efs-pv
spec:
  capacity:
    storage: 10Gi
  volumeMode: Filesystem
  accessModes:
    - ReadWriteMany
  persistentVolumeReclaimPolicy: Retain
  storageClassName: efs-sc
  csi:
    driver: efs.csi.aws.com
    volumeHandle: fs-12345678
```

## Cluster Autoscaler

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: cluster-autoscaler
  namespace: kube-system
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: cluster-autoscaler
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: cluster-autoscaler
subjects:
  - kind: ServiceAccount
    name: cluster-autoscaler
    namespace: kube-system
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: cluster-autoscaler
  namespace: kube-system
spec:
  replicas: 1
  selector:
    matchLabels:
      app: cluster-autoscaler
  template:
    spec:
      serviceAccountName: cluster-autoscaler
      containers:
        - image: registry.k8s.io/autoscaling/cluster-autoscaler:v1.29.0
          name: cluster-autoscaler
          command:
            - /cluster-autoscaler
          args:
            - --cloud-provider=aws
            - --nodes=1:10:my-cluster-nodegroup
            - --scale-down-unneeded-time=10m
            - --scale-down-delay-after-add=10m
            - --expander=random
          env:
            - name: AWS_REGION
              value: ap-northeast-1
```

## 监控与日志

### CloudWatch Container Insights

```bash
# 启用 Container Insights
aws eks update-cluster-config \\
  --name my-cluster \\
  --region ap-northeast-1 \\
  --logging '{"clusterLogging":[{"types":["api","audit","authenticator","controllerManager","scheduler"],"enabled":true}]}'

# 安装 CloudWatch Agent
helm install cloudwatch-agent aws-cloudwatch/aws-cloudwatch-observability \\
  --namespace amazon-cloudwatch \\
  --create-namespace
```

## 故障排除

```bash
# 查看集群状态
aws eks describe-cluster --name my-cluster --region ap-northeast-1

# 更新 kubeconfig
aws eks update-kubeconfig --name my-cluster --region ap-northeast-1

# 查看 Node 问题
kubectl describe nodes

# 查看 Pod 事件
kubectl get events --sort-by='.lastTimestamp'

# 查看 AWS LB Controller 日志
kubectl logs -n kube-system deployment/aws-load-balancer-controller

# 查看 CoreDNS 日志
kubectl logs -n kube-system deployment/coredns -f
```

## 成本优化

- **使用 Spot 实例**：非关键工作负载使用 Spot，最高节省 90%
- **Right-sizing**：定期分析资源使用，调整 Node 类型和数量
- **Cluster Autoscaler**：自动伸缩节点数量
- **Fargate**：无服务器容器，仅按实际使用计费
- **Savings Plans**：承诺使用量换取折扣

## 下一步

- [ArgoCD GitOps 部署](/docs/cicd/argocd.html) — 在 EKS 上部署 ArgoCD
- [Pipeline 设计与规范](/docs/cicd/pipeline.html) — EKS 上的 CI/CD 流水线
- [DevOps 标准化](/docs/cicd/devops.html) — 云原生 DevOps 实践
""",

    # ============================================================
    # Pipeline 设计与规范
    # ============================================================
    "/docs/cicd/pipeline.html": """
# Pipeline 设计与规范

本节介绍企业级 CI/CD 流水线的设计原则、架构模式、编码规范和最佳实践，帮助团队构建可靠、可维护、可扩展的持续交付系统。

## 设计原则

| 原则 | 说明 | 实践 |
|------|------|------|
| **Declarative（声明式）** | 描述期望状态而非步骤 | 使用 YAML/DSL 定义 Pipeline |
| **Idempotent（幂等性）** | 多次执行结果一致 | 独立 Stage，支持重跑 |
| **Atomic（原子性）** | 每个 Stage 独立成功或失败 | 不保存中间状态 |
| **Fast Feedback** | 快速发现问题 | 分层测试，优先快速检查 |
| **Traceable（可追溯）** | 记录每次变更的来龙去脉 | 版本化 Artifacts，元数据关联 |
| **Secure（安全）** | 最小权限，Secret 管理 | IRSA/Vault，不明文存储密钥 |

## 流水线架构

### 经典三层流水线

```
┌──────────────────────────────────────────────────────────┐
│                    CI Pipeline                            │
│  ┌────────┐   ┌────────┐   ┌────────┐   ┌────────┐     │
│  │Checkout│──▶│ Build  │──▶│  Test  │──▶│  Scan  │     │
│  └────────┘   └────────┘   └────────┘   └────────┘     │
│                                            │              │
│  ┌────────┐   ┌────────┐   ┌────────┐     │              │
│  │ Package│◀──│ Package│◀──│Package │     │              │
│  │ Image  │   │ Chart  │   │Bundle  │     │              │
│  └────────┘   └────────┘   └────────┘     │              │
└────────────────────────────────────────────│──────────────┘
                                             ▼
┌──────────────────────────────────────────────────────────┐
│                   CD Pipeline                             │
│  ┌────────────┐   ┌────────────┐   ┌────────────┐       │
│  │  Staging   │──▶│   PrePRD   │──▶│ Production │       │
│  │  Auto-Deploy│   │  Gate/Auto │   │  Canary/%  │       │
│  └────────────┘   └────────────┘   └────────────┘       │
└──────────────────────────────────────────────────────────┘
```

### 组件职责

| 组件 | 职责 | 技术选型 |
|------|------|---------|
| Source | 代码拉取、依赖解析 | GitLab CI/Tekton/Jenkins |
| Build | 编译、打包、镜像构建 | Docker/Buildpacks |
| Test | 单元、集成、E2E 测试 | JUnit/Pytest/Cypress |
| Security | SAST/DAST/依赖扫描 | Trivy/Snyk/Semgrep |
| Publish | 制品库、Helm Chart、Registry | Harbor/ChartMuseum |
| Deploy | 环境部署、配置变更 | ArgoCD/Flagger |
| Monitor | 质量门禁、性能监控 | Prometheus/Grafana |

## GitOps 流水线模式

### 模式一：应用流水线触发 GitOps

```
Code Commit → CI Pipeline → Build Image → Update Git Manifest → ArgoCD Sync
```

```yaml
# CI Pipeline: 构建并更新 GitOps 仓库
stages:
  - build
  - push
  - update-manifest

update-manifest:
  stage: update-manifest
  image: alpine/git
  before_script:
    - git clone https://github.com/example/gitops-repo.git
  script:
    - cd gitops-repo
    - yq e '.spec.source.helm.parameters[0].value = "myapp:new-tag"' -i values/production.yaml
    - git config user.email "ci@example.com"
    - git config user.name "CI Robot"
    - git add values/production.yaml
    - git commit -m "Update myapp to new-tag [skip ci]"
    - git push
```

### 模式二：Trunk-based + GitOps

```yaml
# Feature Branch
feature-xxx → build → test → (merge to main)

# Main Branch (Trunk)
main → build → test → integration-test → deploy-staging → deploy-production
```

## Stage 设计规范

### 快速失败设计

```yaml
stages:
  - lint        # 最快，< 1min
  - unit-test   # 快，< 5min
  - build       # 中等，< 10min
  - security    # 中等，< 5min
  - e2e-test    # 慢，< 30min
  - deploy      # 可变
```

### 条件执行

```yaml
# 仅在特定分支执行
deploy:production:
  stage: deploy
  only:
    - main
    - tags
  rules:
    - if: $CI_COMMIT_BRANCH == "main"
      when: manual

# 仅在变更时执行（增量构建）
build:image:
  rules:
    - if: $CI_PIPELINE_SOURCE == "schedule"
    - if: $CI_COMMIT_BRANCH
      changes:
        - src/**
        - Dockerfile
```

## 制品管理

### 版本号规范（SemVer）

```
MAJOR.MINOR.PATCH[-prerelease]+buildmetadata
1.0.0
1.0.0-alpha.1
1.0.0+20240101.1
```

### Docker 镜像 Tag 策略

| 环境 | Tag 策略 | 示例 |
|------|---------|------|
| Dev | `latest` | `myapp:latest` |
| Feature | Branch name | `myapp:feature-xxx` |
| Staging | Commit SHA | `myapp:a1b2c3d4` |
| Production | Semantic Tag | `myapp:v1.2.3` |

### Helm Chart 版本管理

```yaml
# Chart.yaml
apiVersion: v2
name: myapp
version: 1.2.3
appVersion: "1.2.3"
```

## 环境策略

### 环境类型

| 环境 | 用途 | 触发方式 | 回滚 |
|------|------|---------|------|
| Dev | 开发调试 | Push 触发 | 自动 |
| Test | 功能测试 | PR 触发 | 自动 |
| Staging | 预生产验证 | Merge 触发 | 自动/手动 |
| Pre-Production | 灰度验证 | Tag 触发 | 手动 |
| Production | 最终发布 | 审批后 | 手动 |

### 环境隔离策略

```yaml
# Kubernetes Namespace 隔离
---
apiVersion: v1
kind: Namespace
metadata:
  name: dev
  labels:
    environment: dev
---
apiVersion: v1
kind: Namespace
metadata:
  name: staging
  labels:
    environment: staging
---
apiVersion: v1
kind: Namespace
metadata:
  name: production
  labels:
    environment: production
```

## 测试策略

### 测试金字塔

```
            ┌─────────┐
            │   E2E   │     ← 少量，30min
           ┌─────────┐┌─────────┐
           │Integration│  ← 中等，1h
          ┌─────────┐┌─────────┐┌─────────┐
          │  Unit   │  ← 大量，5min
          └─────────┘└─────────┘└─────────┘
```

### 测试配置示例

```yaml
test:unit:
  stage: test
  script:
    - make test:unit
  coverage: '/Coverage: \d+\.\d+%/'
  artifacts:
    reports:
      junit: reports/unit.xml
      coverage_report:
        coverage_format: cobertura
        path: coverage/cobertura.xml

test:integration:
  stage: test
  services:
    - postgres:15
    - redis:7
    - elasticsearch:8
  script:
    - make test:integration
  artifacts:
    reports:
      junit: reports/integration.xml

test:e2e:
  stage: test
  image: cypress/base:18
  script:
    - npm install
    - npm run cypress:run
  artifacts:
    when: always
    paths:
      - cypress/videos/
      - cypress/screenshots/
```

## 安全门禁

### 扫描矩阵

| 扫描类型 | 工具 | 检查内容 | 阶段 |
|---------|------|---------|------|
| SAST | Semgrep | 代码安全 | Build |
| DAST | OWASP ZAP | 运行时漏洞 | Deploy |
| SCA | Trivy/Snyk | 依赖漏洞 | Build |
| Container | Trivy/Hadolint | 镜像漏洞 | Build |
| IaC | Checkov/Tfsec | 基础设施安全 | Build |

### 质量门禁配置

```yaml
quality-gate:
  stage: verify
  image: curlimages/curl:latest
  script: |
    # 质量门禁检查
    COVERAGE=$(cat coverage-summary.json | jq '.total.lines.percent')
    if (( $(echo "$COVERAGE < 80" | bc -l) )); then
      echo "Coverage $COVERAGE% is below threshold 80%"
      exit 1
    fi

    VULNERABILITIES=$(cat trivy-report.json | jq '.Summary.Critical + .Summary.High')
    if (( VULNERABILITIES > 0 )); then
      echo "Found $VULNERABILITIES critical/high vulnerabilities"
      exit 1
    fi
  allow_failure: false
```

## 通知与集成

### Slack 通知

```yaml
notify:slack:
  stage: notify
  image: curlimages/curl:latest
  script: |
    if [ "$CI_COMMIT_BRANCH" == "main" ]; then
      curl -X POST \
        -H 'Content-Type: application/json' \
        -d "{\"text\":\"✅ Build passed: ${CI_PROJECT_NAME} ${CI_COMMIT_SHA:0:8}\"}" \
        $SLACK_WEBHOOK_URL
    fi
  only:
    - main
  when: on_success
```

### 质量数据上报

```yaml
quality-report:
  stage: report
  image: node:20-alpine
  before_script:
    - npm install -g sonar-scanner
  script:
    - sonar-scanner \\
      -Dsonar.projectKey=${CI_PROJECT_NAME} \\
      -Dsonar.host.url=$SONAR_HOST \\
      -Dsonar.token=$SONAR_TOKEN \\
      -Dsonar.branch.name=$CI_COMMIT_REF_NAME
  only:
    - main
    - merge_requests
```

## 故障排查

```bash
# 本地调试（GitLab CI）
gitlab-runner exec docker --docker-privileged build

# 本地调试（Jenkins）
jenkins-cli -s http://localhost:8080 build <job-name> -s

# Tekton 本地调试
tkn pipelinerun logs <pipelinerun-name> -n default -f

# 查看流水线历史
kubectl get pipelinerun -n default
kubectl describe pipelinerun <pipelinerun-name> -n default
```

## 下一步

- [Jenkins ShareLib](/docs/cicd/sharelib.html) — 共享流水线逻辑
- [GitOps 实践](/docs/cicd/gitops.html) — GitOps 核心原则
- [DevOps 标准化](/docs/cicd/devops.html) — CI/CD 成熟度评估
""",

    # ============================================================
    # Jenkins ShareLib
    # ============================================================
    "/docs/cicd/sharelib.html": """
# Jenkins ShareLib

Jenkins Shared Library 是一种复用流水线逻辑的机制，允许在多个 Pipeline 中共享常用的 Step、函数和变量，提高代码复用性和一致性。

## 目录结构

```
@libs
├── vars/
│   ├── buildApp.groovy          # 全局变量（可直接调用 buildApp()）
│   ├── buildApp.txt             # 文档（可选）
│   ├── deployToK8s.groovy
│   ├── sendNotification.groovy
│   └── notifySlack.groovy
├── src/
│   └── com/
│       └── example/
│           ├── ServiceUtils.groovy    # 类（package com.example）
│           ├── DockerUtils.groovy
│           └── K8sUtils.groovy
└── resources/
    └── templates/
        └── email-template.html
```

## 全局变量（Vars）

### 基础全局变量

```groovy
// vars/buildImage.groovy
def call(String imageName, String tag, String registry = 'registry.example.com') {
    pipeline {
        agent any
    }

    steps {
        script {
            def fullImage = "${registry}/${imageName}:${tag}"
            echo "Building image: ${fullImage}"

            sh \'\'\'
                docker build -t ${fullImage} .
                docker push ${fullImage}
            \'\'\'

            return fullImage
        }
    }
}
```

### 带参数的全流程构建

```groovy
// vars/buildAndDeploy.groovy
def call(Map config) {
    def imageName = config.imageName ?: 'myapp'
    def registry = config.registry ?: 'registry.example.com'
    def branch = config.branch ?: env.BRANCH_NAME
    def environment = config.environment ?: 'staging'
    def credentialsId = config.credentialsId ?: 'docker-hub'

    pipeline {
        agent { label 'docker' }

        options {
            timeout(time: 30, unit: 'MINUTES')
            buildDiscarder(logRotator(numToKeepStr: '10'))
        }

        stages {
            stage('Checkout') {
                steps {
                    checkout scm
                }
            }

            stage('Build') {
                steps {
                    script {
                        def image = buildImage(imageName, branch, registry)
                        env.IMAGE_FULL = image
                    }
                }
            }

            stage('Test') {
                steps {
                    sh 'make test'
                }
                post {
                    always {
                        junit '**/test-results/*.xml'
                    }
                }
            }

            stage('Deploy') {
                when {
                    branch 'main'
                }
                steps {
                    script {
                        deployToK8s(image: env.IMAGE_FULL, environment: environment)
                    }
                }
            }
        }

        post {
            success {
                notifySlack("✅ Build succeeded: ${env.IMAGE_FULL}")
            }
            failure {
                notifySlack("❌ Build failed: ${env.JOB_NAME} ${env.BUILD_NUMBER}")
            }
        }
    }
}
```

## src 目录下的类

### DockerUtils

```groovy
// src/com/example/DockerUtils.groovy
package com.example

class DockerUtils implements Serializable {

    private static String registry
    private static String credentialsId

    DockerUtils(String registry, String credentialsId) {
        this.registry = registry
        this.credentialsId = credentialsId
    }

    String buildAndPush(String context, String tag) {
        def image = "${registry}/${context}:${tag}"
        sh "docker build -t ${image} ${context}"
        docker.withRegistry("https://${registry}", credentialsId) {
            sh "docker push ${image}"
        }
        return image
    }

    void pull(String image) {
        docker.withRegistry("https://${registry}", credentialsId) {
            sh "docker pull ${image}"
        }
    }

    String generateTag(String branch, String commitSha) {
        def timestamp = new Date().format('yyyyMMddHHmmss', TimeZone.getTimeZone('UTC'))
        if (branch == 'main') {
            return "latest"
        }
        return "${branch}-${commitSha[0..7]}-${timestamp}"
    }
}
```

### K8sUtils

```groovy
// src/com/example/K8sUtils.groovy
package com.example

import com.cloudbees.groovy.cps.NonCPS

class K8sUtils implements Serializable {

    private String context
    private String namespace

    K8sUtils(String context, String namespace) {
        this.context = context
        this.namespace = namespace
    }

    void applyYaml(String yamlPath) {
        sh "kubectl --context=${context} apply -f ${yamlPath} -n ${namespace}"
    }

    void rolloutStatus(String deployment) {
        sh "kubectl --context=${context} rollout status deployment/${deployment} -n ${namespace}"
    }

    void setImage(String deployment, String container, String image) {
        sh "kubectl --context=${context} set image deployment/${deployment} ${container}=${image} -n ${namespace}"
    }

    void rollback(String deployment) {
        sh "kubectl --context=${context} rollout undo deployment/${deployment} -n ${namespace}"
    }

    Map getPodStatus(String label) {
        def output = sh(
            script: "kubectl --context=${context} get pods -n ${namespace} -l ${label} -o json",
            returnStdout: true
        )
        return new groovy.json.JsonSlurper().parseText(output)
    }
}
```

## 在 Pipeline 中使用

### Jenkinsfile

```groovy
@Library('shared-library@main') _

// 使用全局变量
buildImage('myapp', 'v1.0.0')

// 使用类
def dockerUtils = new com.example.DockerUtils('registry.example.com', 'docker-hub')
def image = dockerUtils.buildAndPush('myapp', 'main')
```

### 带参数的 Pipeline

```groovy
@Library('shared-library@main') _

pipeline {
    agent any

    parameters {
        string(name: 'IMAGE_TAG', defaultValue: 'latest', description: 'Docker image tag')
        choice(name: 'ENVIRONMENT', choices: ['dev', 'staging', 'production'], description: 'Deploy environment')
        booleanParam(name: 'SKIP_TESTS', defaultValue: false, description: 'Skip test stage')
    }

    options {
        timeout(time: 1, unit: 'HOURS')
        buildDiscarder(logRotator(numToKeepStr: '30'))
    }

    stages {
        stage('Build') {
            steps {
                script {
                    def dockerUtils = new com.example.DockerUtils('registry.example.com', 'docker-hub')
                    env.FULL_IMAGE = dockerUtils.buildAndPush('myapp', params.IMAGE_TAG)
                }
            }
        }

        stage('Test') {
            when {
                expression { params.SKIP_TESTS == false }
            }
            steps {
                sh 'make test'
            }
        }

        stage('Deploy') {
            steps {
                script {
                    def k8s = new com.example.K8sUtils('production', params.ENVIRONMENT)
                    k8s.applyYaml('k8s/deployment.yaml')
                    k8s.rolloutStatus('myapp')
                }
            }
        }
    }
}
```

## 共享库配置

### Global Pipeline Libraries（全局）

在 `Manage Jenkins → Configure System → Global Pipeline Libraries`：

- **Name**: `shared-library`
- **Default version**: `main`
- **Repository URL**: `https://github.com/example/jenkins-shared-library`
- **Credentials**: SSH Key 或 Username/Password

### Folder-level Libraries

在文件夹配置中添加共享库，仅对该文件夹内的 Job 可见。

## 测试共享库

### 使用 JenkinsPipelineUnit 测试

```groovy
// test/com/example/DockerUtilsTest.groovy
class DockerUtilsTest extends Specification {

    @Shared
    def jenkinsRule = new JenkinsRule()

    def "test build and push"() {
        setup:
        def pipeline = jenkinsRule.createProject(WorkflowJob)
        pipeline.script = '''
            @Library('shared-library') _
            def dockerUtils = new com.example.DockerUtils('registry.example.com', 'docker-hub')
            def image = dockerUtils.buildAndPush('myapp', 'test')
            echo "Image: ${image}"
        '''

        when:
        def build = pipeline.scheduleBuild2(0).get()

        then:
        build.result == Result.SUCCESS
        build.logFile.text.contains('Image: registry.example.com/myapp:test')
    }
}
```

## 文档生成

为全局变量创建 `.txt` 文件，Jenkins 会自动生成文档：

```groovy
// vars/buildImage.txt
## buildImage
Builds a Docker image and pushes to registry.

### Parameters
- `imageName` (String): Name of the image to build
- `tag` (String): Image tag
- `registry` (String, optional): Registry URL, defaults to 'registry.example.com'

### Example
```groovy
buildImage('myapp', 'v1.0.0')
```

### Notes
- Requires Docker daemon access
- Uses Kaniko for Kubernetes builds
```

## 版本管理

### 使用 Git Tag 管理版本

```groovy
@Library('shared-library@1.2.0') _
```

### Changelog 策略

```markdown
# v1.2.0
- Added: `buildImage()` global variable
- Fixed: K8sUtils.rolloutStatus() timeout issue
- Changed: Default registry to registry.example.com

# v1.1.0
- Added: DockerUtils class
- Added: K8sUtils class
```

## 最佳实践

- **版本锁定**：生产环境使用固定版本 `@Library('shared-library@v1.0.0')`
- **文档完整**：为每个全局变量编写 `.txt` 文档
- **测试覆盖**：使用 JenkinsPipelineUnit 编写单元测试
- **幂等性**：Step 应可重复执行
- **错误处理**：明确异常信息，提供回滚机制
- **最小权限**：共享库不持有敏感信息，通过参数传入

## 下一步

- [Jenkins 自动化构建](/docs/cicd/jenkins.html) — Jenkins 基础与进阶
- [GitOps 实践](/docs/cicd/gitops.html) — GitOps 部署模式
- [DevOps 标准化](/docs/cicd/devops.html) — 共享库治理
""",

    # ============================================================
    # GitOps 实践
    # ============================================================
    "/docs/cicd/gitops.html": """
# GitOps 实践

GitOps 是一种以 Git 为唯一真相来源的运维方法论，通过声明式配置管理基础设施和应用，实现持续部署、环境一致性审核和快速回滚。

## 核心理念

| 理念 | 说明 |
|------|------|
| **Git as Single Source of Truth** | 所有配置存储在 Git 中 |
| **Self-Service** | 开发人员自助部署，无需运维介入 |
| **Auditability** | 每次变更都有完整的审计日志 |
| **Idempotent** | 多次应用同一配置结果一致 |
| **Fast Rollback** | 一行命令回滚到任意版本 |

## GitOps 工作流

```
┌─────────────────────────────────────────────────────────────────┐
│                        Developer                                │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                     Code Repository                             │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │  myapp/                                                 │    │
│  │  ├── src/                   ← 应用代码                  │    │
│  │  ├── k8s/                   ← Kubernetes 配置文件       │    │
│  │  │   ├── base/                                       │    │
│  │  │   │   ├── deployment.yaml                         │    │
│  │  │   │   ├── service.yaml                            │    │
│  │  │   │   └── ingress.yaml                            │    │
│  │  │   └── overlays/                                    │    │
│  │  │       ├── staging/                                 │    │
│  │  │       │   └── kustomization.yaml                   │    │
│  │  │       └── production/                              │    │
│  │  │           └── kustomization.yaml                   │    │
│  │  └── Jenkinsfile                                         │    │
│  └─────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    CI Pipeline                                  │
│  Code Commit → Build → Test → Build Image → Push to Registry   │
│                              │                                   │
│                              ▼                                   │
│                     GitOps Repository                           │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │  gitops-repo/                                          │    │
│  │  ├── apps/                                             │    │
│  │  │   └── myapp/                                        │    │
│  │  │       ├── staging.yaml     ← 引用新镜像             │    │
│  │  │       └── production.yaml  ← 引用新镜像（可选）     │    │
│  │  └── infrastructure/                                   │    │
│  └─────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    CD Tool (ArgoCD/Flux)                        │
│                              │                                   │
│         ┌────────────────────┼────────────────────┐             │
│         ▼                    ▼                    ▼             │
│  ┌─────────────┐      ┌─────────────┐      ┌─────────────┐       │
│  │   Staging   │      │  Pre-Prod   │      │ Production │       │
│  │   Cluster   │      │   Cluster   │      │   Cluster  │       │
│  └─────────────┘      └─────────────┘      └─────────────┘       │
└─────────────────────────────────────────────────────────────────┘
```

## GitOps 仓库设计

### 仓库分离策略

**策略一：App Repo 包含 K8s 配置（推荐小型团队）**

```
app-repo/
├── src/
├── Dockerfile
└── k8s/
    ├── base/
    └── overlays/
```

**策略二：独立 GitOps Repo（推荐大型团队）**

```
gitops-repo/
├── apps/
│   ├── myapp/
│   │   ├── base/
│   │   └── overlays/
│   └── otherapp/
├── infrastructure/
│   ├── networking/
│   ├── monitoring/
│   └── databases/
└── clusters/
    ├── staging/
    └── production/
```

## Kustomize 多环境管理

### 基础配置

```yaml
# k8s/base/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: myapp
spec:
  replicas: 3
  selector:
    matchLabels:
      app: myapp
  template:
    metadata:
      labels:
        app: myapp
    spec:
      containers:
        - name: myapp
          image: myapp:latest
          ports:
            - containerPort: 8080
          resources:
            requests:
              cpu: "100m"
              memory: "128Mi"
            limits:
              cpu: "500m"
              memory: "512Mi"
          readinessProbe:
            httpGet:
              path: /health
              port: 8080
            initialDelaySeconds: 5
            periodSeconds: 10
```

### Staging Overlay

```yaml
# k8s/overlays/staging/kustomization.yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization

resources:
  - ../../base

namespace: staging

commonLabels:
  environment: staging

replicas:
  - name: myapp
    count: 2

images:
  - name: myapp
    newTag: "staging-latest"

patches:
  - target:
      kind: Deployment
      name: myapp
    patch: |
      - op: replace
        path: /spec/replicas
        value: 2
```

### Production Overlay

```yaml
# k8s/overlays/production/kustomization.yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization

resources:
  - ../../base

namespace: production

commonLabels:
  environment: production

replicas:
  - name: myapp
    count: 5

images:
  - name: myapp
    newTag: "v1.2.3"

patches:
  - target:
      kind: Deployment
      name: myapp
    patch: |
      - op: replace
        path: /spec/replicas
        value: 5
      - op: replace
        path: /spec/strategy/rollingUpdate/maxUnavailable
        value: 1
      - op: replace
        path: /spec/strategy/rollingUpdate/maxSurge
        value: 2
```

## Helm + GitOps

### GitOps 友好的 Helm Release

```yaml
# gitops/apps/myapp/production.yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: myapp-production
  namespace: argocd
spec:
  project: default
  source:
    repoURL: https://charts.example.com
    chart: myapp
    targetRevision: "1.2.3"
    helm:
      valueFiles:
        - values-production.yaml
      parameters:
        - name: replicaCount
          value: "5"
        - name: image.tag
          value: "v1.2.3"
  destination:
    server: https://kubernetes.default.svc
    namespace: production
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
```

## 镜像自动更新

### Renovate Bot

```json
// renovate.json
{
  "packageRules": [
    {
      "matchDatasources": ["docker"],
      "groupName": "app-images",
      "labels": ["dependencies"]
    }
  ],
  "regexManagers": [
    {
      "fileMatch": ["^.*\\.yaml$"],
      "matchStrings": [
        "image:\\s*['\"]?(? <dep>myapp[^ '\"]*):(? <version>[^ '\"]*)['\"]?"
      ],
      "datasourceTemplate": "docker",
      "versioningTemplate": "docker"
    }
  ]
}
```

### Image Updater

```yaml
# argocd-image-updater-config
apiVersion: v1
kind: ConfigMap
metadata:
  name: argocd-image-updater-config
data:
  logs.key: debug
  registries.conf: /etc/containersregistries.conf
```

## 环境晋升（Promotion）

### Git Tag 触发生产部署

```bash
# 开发触发 Staging 自动部署
git commit -m "Update myapp"
git push origin feature-branch

# Merge 到 main 后 Staging 自动部署
git checkout main
git merge feature-branch
git push origin main

# 打标签后 Production 部署
git tag v1.2.3
git push origin v1.2.3
```

### Promotion Pipeline

```yaml
# promotion.yaml
apiVersion: tekton.dev/v1beta1
kind: Pipeline
metadata:
  name: image-promotion
spec:
  params:
    - name: image
    - name: fromEnv
    - name: toEnv
  tasks:
    - name: update-staging
      when:
        - input: $(params.toEnv)
          operator: in
          values: ["production"]
      taskRef:
        name: update-gitops
      params:
        - name: image
          value: $(params.image)
        - name: path
          value: apps/myapp/production/values.yaml
```

## 安全与合规

### RBAC 隔离

```yaml
# argocd-project.yaml
apiVersion: argoproj.io/v1alpha1
kind: AppProject
metadata:
  name: myapp
  namespace: argocd
spec:
  description: MyApp Project
  sourceRepos:
    - https://github.com/example/*
    - https://charts.example.com
  destinations:
    - server: https://kubernetes.default.svc
      namespace: myapp-*
  namespaceResourceBlacklist:
    - group: ""
      kind: ResourceQuota
    - group: ""
      kind: LimitRange
  roles:
    - name: developer
      groups:
        - myapp-developers
      policies:
        - p, proj:myapp:developer, applications, *, myapp/*, allow
```

### 审计日志

ArgoCD 会自动记录所有同步和变更操作：

```bash
# 查看应用历史
argocd app history myapp

# 查看具体变更
argocd app diff myapp

# 导出审计日志
argocd admin notifications trigger list
argocd admin settings log level debug
```

## 回滚策略

### ArgoCD 自动回滚

```bash
# 查看历史
argocd app history myapp

# 回滚到指定版本
argocd app rollback myapp <revision>

# 自动回滚（Sync 失败时）
# 在 Application spec 中设置
syncPolicy:
  automated:
    selfHeal: true
    prune: true
```

### Git 原生回滚

```bash
# 回滚 GitOps 仓库
git revert HEAD
git push origin main

# 或者使用 git reset
git reset --hard <previous-commit>
git push --force
```

## 多集群管理

### 集群注册

```bash
# 添加集群到 ArgoCD
argocd cluster add <context-name> \\
  --name production \\
  --system-namespace argocd

# 查看集群列表
argocd cluster list
```

### Application 跨集群部署

```yaml
# 部署到生产集群
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: myapp-production
spec:
  destination:
    server: https://eks-production.example.com
    namespace: production
```

## 最佳实践

- **仓库分离**：App 代码与 K8s 配置分离，GitOps Repo 独立管理
- **小而频繁**：避免大变更，每次 Merge 小步提交
- **Kustomize Overlays**：不同环境使用 Overlay 而非 Helm Values
- **不可变镜像**：镜像 Tag 使用 SHA，不要使用 `latest`
- **环境晋升**：从 Dev → Staging → Production 逐步验证
- **Git Permission**：合并代码需要 PR 审查，禁止直接 Push
- **自愈能力**：启用 ArgoCD/Flux 的 selfHeal 功能

## 下一步

- [ArgoCD GitOps 部署](/docs/cicd/argocd.html) — ArgoCD 详细配置
- [Pipeline 设计与规范](/docs/cicd/pipeline.html) — 流水线设计模式
- [DevOps 标准化](/docs/cicd/devops.html) — GitOps 成熟度评估
""",

    # ============================================================
    # DevOps 标准化
    # ============================================================
    "/docs/cicd/devops.html": """
# DevOps 标准化

DevOps 标准化是将人员、流程、技术工具统一协调的实践，建立可重复、可度量、可改进的交付能力。本节涵盖 DevOps 成熟度评估、标准化流程、度量指标和组织转型。

## DevOps 成熟度模型

### 成熟度级别

| 级别 | 名称 | 特征 |
|------|------|------|
| **L1: 初始级** | 手工运维 | 手动部署，环境不一致，无监控 |
| **L2: 基础级** | 初步自动化 | 有 CI，基础测试，文档不完整 |
| **L3: 规范级** | 标准化流程 | 完整 CI/CD，环境标准化，有度量 |
| **L4: 量化级** | 数据驱动 | SLO/SLI，自动化质量门禁，效能度量 |
| **L5: 优化级** | 持续改进 | Chaos Engineering，AI 运维，自优化 |

### 成熟度评估维度

| 维度 | L1 | L2 | L3 | L4 | L5 |
|------|----|----|----|----|-----|
| **流程标准化** | 无 | 部分 | 完整 | 量化 | 优化 |
| **自动化程度** | <20% | 40% | 70% | 90% | 99% |
| **部署频率** | 月/季度 | 周 | 日 | 时 | 分 |
| **变更前置时间** | 周 | 天 | 小时 | 分钟 | 秒 |
| **MTTR** | 天 | 小时 | 小时 | 分钟 | 秒 |
| **发布成功率** | <50% | 70% | 85% | 95% | 99%+ |

## CI/CD 标准化

### 标准化流程图

```
Code → Commit → Build → Test → Scan → Package → Staging → Pre-Prod → Production
  │      │       │      │      │       │         │         │          │
  └──Git─┘      │      │      │       │         │         │          │
          Hooks │      │      │       │         │         │          │
           Auto │      │      │       │         │         │          │
               Gate│      │       │         │         │          │
              PR  │      │       │         │         │          │
            Review      │       │         │         │          │
                   Auto  │       │         │         │          │
                  Smoke  │       │         │         │          │
                     Unit│       │         │         │          │
                    Integ│       │         │         │          │
                       Scan│       │         │          │
                    Image│       │         │          │
                   Verify│       │         │          │
                          Helm│         │          │
                         Chart│         │          │
                            Promote│         │          │
                           Manual│          │          │
                           Gate │          │          │
                              Deploy│          │          │
                             Verify│          │          │
                                Monitor◀─────────┘          │
```

### Pipeline 标准模板

```yaml
# 标准 CI/CD Pipeline
stages:
  - checkout
  - build
  - test
  - security
  - package
  - deploy-staging
  - verify-staging
  - deploy-production
  - verify-production

variables:
  DOCKER_REGISTRY: registry.example.com
  HELM_REPO: charts.example.com
  SonarHost: https://sonar.example.com

workflow:
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
      variables:
        TARGET_ENV: "dev"
    - if: $CI_COMMIT_BRANCH == "main"
      variables:
        TARGET_ENV: "staging"
    - if: $CI_COMMIT_TAG
      variables:
        TARGET_ENV: "production"
```

## 技术栈标准化

### 语言运行时标准

| 语言 | 版本 | 构建工具 | 测试框架 |
|------|------|---------|---------|
| Java | 17/21 | Maven 3.9+ / Gradle 8+ | JUnit 5 |
| Node.js | 20 LTS | npm 10+ | Jest/Vitest |
| Python | 3.11+ | Poetry/Pipenv | pytest |
| Go | 1.22+ | go build | go test |
| Rust | 1.75+ | Cargo | cargo test |

### 容器标准

```dockerfile
# 标准 Dockerfile 模板
FROM eclipse-temurin:17-jdk-alpine AS builder

WORKDIR /build

# 复制依赖文件先下载，避免每次修改源码都重新下载
COPY pom.xml .
RUN mvn dependency:go-offline -B

# 复制源码并构建
COPY src ./src
RUN mvn package -DskipTests

# 运行镜像
FROM eclipse-temurin:17-jre-alpine

RUN addgroup -g 1001 -S appgroup && \\
    adduser -u 1001 -S appuser -G appgroup

WORKDIR /home/appuser

COPY --from=builder /build/target/*.jar app.jar

USER appuser

ENTRYPOINT ["java", "-jar", "app.jar"]
```

### Kubernetes 资源标准

```yaml
# 标准 Deployment
apiVersion: apps/v1
kind: Deployment
metadata:
  name: myapp
  labels:
    app.kubernetes.io/name: myapp
    app.kubernetes.io/version: "1.0.0"
    app.kubernetes.io/managed-by: ArgoCD
spec:
  replicas: 3
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxUnavailable: 0
      maxSurge: 1
  selector:
    matchLabels:
      app.kubernetes.io/name: myapp
  template:
    metadata:
      labels:
        app.kubernetes.io/name: myapp
        app.kubernetes.io/version: "1.0.0"
    spec:
      terminationGracePeriodSeconds: 60
      containers:
        - name: myapp
          image: myapp:1.0.0
          ports:
            - name: http
              containerPort: 8080
          resources:
            requests:
              cpu: 100m
              memory: 128Mi
            limits:
              cpu: 500m
              memory: 512Mi
          livenessProbe:
            httpGet:
              path: /health/live
              port: http
            initialDelaySeconds: 10
            periodSeconds: 10
          readinessProbe:
            httpGet:
              path: /health/ready
              port: http
            initialDelaySeconds: 5
            periodSeconds: 5
          lifecycle:
            preStop:
              exec:
                command: ["/bin/sh", "-c", "sleep 10"]
```

## 环境管理标准

### 环境定义

| 环境 | 用途 | 数据 | 自动部署 | 审批 |
|------|------|------|---------|------|
| Dev | 开发调试 | Mock/Sample | Yes | No |
| Test | 功能测试 | 匿名数据 | Yes | No |
| Staging | 预生产 | 脱敏数据 | Yes | No |
| Pre-Prod | 灰度验证 | 生产镜像 | Yes | Lead |
| Production | 最终用户 | 真实数据 | No | Manager |

### 配置管理矩阵

| 配置类型 | 存储位置 | 版本控制 | 管理方式 |
|---------|---------|---------|---------|
| 代码 | Git | Yes | PR 审查 |
| Helm Values | Git | Yes | GitOps |
| Secret | Vault | No | IRSA/Secret Manager |
| Feature Flag | LaunchDarkly | No | SDK |
| ConfigMap | Git + Kustomize | Yes | ArgoCD |

## 度量指标（DORA）

### 四大关键指标

| 指标 | 定义 | Elite | High | Medium | Low |
|------|------|-------|------|--------|-----|
| **部署频率** | 生产部署频率 | 按需 | 日/周 | 周/月 | 月/季 |
| **变更前置时间** | Commit 到 Production | <1h | 1天-1周 | 1周-1月 | >1月 |
| **MTTR** | 故障恢复时间 | <1h | <1天 | 1天-1周 | >1周 |
| **变更失败率** | 变更导致的失败 | 0-5% | 5-10% | 10-15% | >15% |

### 辅助指标

```yaml
metrics:
  - name: pipeline-success-rate
    description: Pipeline success rate
    target: "> 90%"
  - name: test-coverage
    description: Code test coverage
    target: "> 80%"
  - name: build-duration
    description: Average build time
    target: "< 15 min"
  - name: deployment-duration
    description: Deployment time
    target: "< 5 min"
  - name: mean-time-to-detect
    description: Average time to detect issue
    target: "< 5 min"
```

## 安全标准（DevSecOps）

### 安全左移

```
Plan → Code → Build → Test → Deploy → Operate → Monitor
  │      │      │       │       │        │         │
 SAST   SAST   SAST   DAST    IAST    Runtime   │
        Dependency   Container  Runtime   │
           Scan       Scan     Protection │
```

### 安全检查清单

- [ ] 代码扫描（SAST）：Semgrep/Checkmarx
- [ ] 依赖扫描（SCA）：Trivy/Snyk/Dependabot
- [ ] 镜像扫描：Trivy/Hadolint
- [ ] 容器基线：CIS Benchmark
- [ ] Secret 检测：Gitleaks/TruffleHog
- [ ] IaC 扫描：Checkov/Tfsec
- [ ] DAST：OWASP ZAP/Nessus
- [ ] 漏洞修复 SLA：Critical < 24h，High < 7d

## 文档标准

### 必需文档

| 文档 | 位置 | 更新频率 | 负责人 |
|------|------|---------|------|
| README.md | Repo Root | PR 时 | 开发 |
| ARCHITECTURE.md | Docs | 季度 | 架构师 |
| API 文档 | Swagger/OpenAPI | CI 自动 | 开发 |
| Runbook | Wiki/Confluence | 变更时 | SRE |
| Onboarding | Wiki | 季度 | Team Lead |

### README 模板

```markdown
# MyApp

应用描述

## 快速开始

## 架构

## 开发指南

## 部署

## 配置

## 监控

## License
```

## 培训与认证

### 技能矩阵

| 角色 | 必需技能 | 推荐技能 |
|------|---------|---------|
| Dev | Git, CI/CD, Docker, K8s 基础 | GitOps, Security |
| Sr. Dev | Dev + K8s 进阶, Observability | Chaos Engineering |
| SRE | K8s, Observability, Incident Response | Platform Engineering |
| Platform | K8s, IaC, Security, DevOps | FinOps, AI/ML |

### 认证路径

```
Junior Dev → Mid Dev → Sr. Dev → Staff → Principal
    │           │          │          │
    └───────────┴──────────┴──────────► DevOps Champion
                                        │
                                  Platform Engineer
                                        │
                                    SRE / FinOps
```

## 持续改进

### 回顾会议（Retrospective）

- **频率**：每两周
- **内容**：识别改进点，设定 Action Items
- **追踪**：Backlog → In Progress → Done

### 改进 OKR 示例

```
Objective: 提升交付效能
Key Results:
- 部署频率从周提升到日
- MTTR 从 4h 降低到 1h
- 变更失败率从 15% 降低到 5%
- 构建时间从 20min 降低到 10min
```

## 下一步

- [Jenkins 自动化构建](/docs/cicd/jenkins.html) — Jenkins 基础与进阶
- [ArgoCD GitOps 部署](/docs/cicd/argocd.html) — GitOps 持续交付
- [Pipeline 设计与规范](/docs/cicd/pipeline.html) — 流水线设计模式
- [AWS EKS 集群](/docs/cicd/eks.html) — 云原生基础设施
""",

}
