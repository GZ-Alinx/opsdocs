# -*- coding: utf-8 -*-
"""基础设施内容 — Terraform 自动化"""

CONTENT = {

    # ═══════════════════════════════════════════════════════
    # Terraform 自动化
    # ═══════════════════════════════════════════════════════
    "terraform": """
# Terraform 自动化

## 概述

HashiCorp Terraform 是开源的基础设施即代码（Infrastructure as Code, IaC）工具，通过声明式配置文件管理云资源。支持 AWS、Azure、GCP、阿里云等 100+ Provider，以 HCL（HCL 语法）为配置语言，支持状态管理、计划预览、并行执行、资源图谱等特性。

**核心特性：**

- **声明式配置** — 描述"要什么"而非"如何做"
- **执行计划** — `terraform plan` 预览变更，防止误操作
- **状态管理** — 跟踪资源实际状态，支持远程状态存储（S3、DynamoDB 锁）
- **模块化** — Module 复用基础设施模式
- **多云支持** — 统一工具管理多云资源
- **团队协作** — 工作区（Workspace）、锁机制防止并发冲突

## 安装与配置

### Linux/macOS 安装

```bash
# 直接下载二进制（推荐）
curl -fsSL https://releases.hashicorp.com/terraform/1.6.6/terraform_1.6.6_linux_amd64.zip -o /tmp/terraform.zip
sudo unzip /tmp/terraform.zip -d /usr/local/bin/
terraform version

# 或使用 tfenv 管理多版本
brew install tfenv
tfenv install 1.6.6
tfenv use 1.6.6
```

### Docker 使用

```bash
# 运行 Terraform 容器（别名）
alias terraform='docker run --rm -it -v $(pwd):/workspace -w /workspace hashicorp/terraform:1.6.6'

# 持久化配置和插件
docker run --rm -it \\
  -v ~/.aws:/root/.aws:ro \\
  -v $(pwd):/workspace \\
  -w /workspace \\
  -e AWS_PROFILE=prod \\
  hashicorp/terraform:1.6.6 init
```

### AWS Provider 配置

```hcl
# versions.tf
terraform {
  required_version = ">= 1.6.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }

  # 远程状态存储（S3 + DynamoDB 锁）
  backend "s3" {
    bucket         = "prod-terraform-state"
    key            = "network/terraform.tfstate"
    region         = "us-east-1"
    encrypt        = true
    dynamodb_table = "terraform-locks"
  }
}

provider "aws" {
  region = "us-east-1"

  # 多账号配置
  alias = "prod"

  default_tags {
    tags = {
      Environment = "production"
      ManagedBy   = "terraform"
      Project     = "opsdocs"
    }
  }
}
```

## 核心语法

### 资源定义

```hcl
# VPC 创建
resource "aws_vpc" "prod" {
  cidr_block           = "10.0.0.0/16"
  enable_dns_hostnames = true
  enable_dns_support   = true

  tags = {
    Name = "prod-vpc"
  }
}

# 子网
resource "aws_subnet" "prod_private_1" {
  vpc_id                  = aws_vpc.prod.id
  cidr_block              = "10.0.1.0/24"
  availability_zone       = "us-east-1a"
  map_public_ip_on_launch = false

  tags = {
    Name = "prod-private-subnet-az1"
    Tier = "private"
  }
}

resource "aws_subnet" "prod_public_1" {
  vpc_id                  = aws_vpc.prod.id
  cidr_block              = "10.0.2.0/24"
  availability_zone       = "us-east-1a"
  map_public_ip_on_launch = true

  tags = {
    Name = "prod-public-subnet-az1"
    Tier = "public"
  }
}

# 互联网网关
resource "aws_internet_gateway" "prod" {
  vpc_id = aws_vpc.prod.id

  tags = {
    Name = "prod-igw"
  }
}

# 路由表
resource "aws_route_table" "prod_public" {
  vpc_id = aws_vpc.prod.id

  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.prod.id
  }

  tags = {
    Name = "prod-public-rt"
  }
}

resource "aws_route_table_association" "prod_public_1" {
  subnet_id      = aws_subnet.prod_public_1.id
  route_table_id = aws_route_table.prod_public.id
}
```

### 数据源（Data Source）

```hcl
# 查询现有 AMI
data "aws_ami" "ubuntu" {
  most_recent = true
  owners      = ["099720109477"]  # Canonical

  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd/ubuntu-22.04-amd64-server-*"]
  }

  filter {
    name   = "virtualization-type"
    values = ["hvm"]
  }
}

# 查询可用区
data "aws_availability_zones" "available" {
  state = "available"
}

# 查询 IAM 角色
data "aws_iam_role" "ecs_task_role" {
  name = "ecsTaskExecutionRole"
}
```

### 变量与输出

```hcl
# variables.tf
variable "environment" {
  type        = string
  description = "环境名称"
  default     = "prod"
}

variable "vpc_cidr" {
  type        = string
  description = "VPC CIDR 段"
  default     = "10.0.0.0/16"

  validation {
    condition     = can(cidrhost(var.vpc_cidr, 0)) != null
    error_message = "无效的 CIDR 格式。"
  }
}

variable "availability_zones" {
  type        = list(string)
  description = "可用区列表"
  default     = ["us-east-1a", "us-east-1b", "us-east-1c"]
}

variable "tags" {
  type        = map(string)
  description = "全局标签"
  default     = {}
}

# outputs.tf
output "vpc_id" {
  description = "VPC ID"
  value       = aws_vpc.prod.id
}

output "private_subnet_ids" {
  description = "私有子网 ID 列表"
  value       = [aws_subnet.prod_private_1.id, aws_subnet.prod_private_2.id]
}

output "public_subnet_ids" {
  description = "公有子网 ID 列表"
  value       = [aws_subnet.prod_public_1.id, aws_subnet.prod_public_2.id]
}

output "vpc_cidr" {
  description = "VPC CIDR"
  value       = aws_vpc.prod.cidr_block
}
```

### 循环与条件

```hcl
# Count 循环（创建多个资源）
resource "aws_subnet" "private" {
  count = 3

  vpc_id                  = aws_vpc.prod.id
  cidr_block              = cidrsubnet(var.vpc_cidr, 8, count.index + 1)
  availability_zone       = data.aws_availability_zones.available.names[count.index]
  map_public_ip_on_launch = false

  tags = {
    Name = "private-subnet-${count.index + 1}"
  }
}

# for_each 循环（创建 Map 资源，更精细控制）
resource "aws_security_group" "app" {
  for_each = toset(["web", "api", "worker"])

  name        = "sg-${each.value}"
  description = "Security group for ${each.value}"
  vpc_id      = aws_vpc.prod.id

  ingress {
    from_port   = each.value == "web" ? 80 : (each.value == "api" ? 8080 : 9000)
    to_port     = each.value == "web" ? 80 : (each.value == "api" ? 8080 : 9000)
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "sg-${each.value}"
  }
}

# 条件表达式
resource "aws_db_instance" "prod" {
  # ...
  multi_az               = var.enable_multi_az ? true : false
  backup_retention_period = var.environment == "prod" ? 14 : 1
}
```

### 本地资源（Local Values）

```hcl
locals {
  common_tags = {
    Environment = var.environment
    Project     = "opsdocs"
    ManagedBy   = "terraform"
  }

  # 合并标签
  all_tags = merge(local.common_tags, var.tags)

  # 常用 CIDR 计算
  private_subnets = {
    az1 = cidrsubnet(var.vpc_cidr, 8, 1)
    az2 = cidrsubnet(var.vpc_cidr, 8, 2)
    az3 = cidrsubnet(var.vpc_cidr, 8, 3)
  }
}

resource "aws_vpc" "prod" {
  # ...
  tags = local.all_tags
}
```

### 模块（Module）

```hcl
# modules/vpc/main.tf
variable "vpc_cidr" { type = string }
variable "environment" { type = string }

resource "aws_vpc" "main" {
  cidr_block = var.vpc_cidr
  tags       = { Name = "${var.environment}-vpc" }
}

output "vpc_id" {
  value = aws_vpc.main.id
}

# 调用模块
module "vpc" {
  source = "./modules/vpc"

  vpc_cidr     = "10.0.0.0/16"
  environment  = "prod"
}
```

## 状态管理

### 本地 vs 远程状态

```hcl
# 本地状态（不推荐生产使用）
terraform {
  backend "local" {
    path = "terraform.tfstate"
  }
}

# 远程状态（S3 + DynamoDB 锁）
terraform {
  backend "s3" {
    bucket         = "prod-terraform-state"
    key            = "network/terraform.tfstate"
    region         = "us-east-1"
    encrypt        = true
    dynamodb_table = "terraform-locks"
  }
}
```

### State 锁定表

```bash
# 创建 DynamoDB 锁表
aws dynamodb create-table \\
  --table-name terraform-locks \\
  --attribute-definitions AttributeName=LockID,AttributeType=S \\
  --key-schema AttributeName=LockID,KeyType=HASH \\
  --billing-mode PAY_PER_REQUEST
```

### State 操作

```bash
# 查看当前 state
terraform state list

# 查看特定资源
terraform state show aws_vpc.prod

# 移动资源（资源重构时使用）
terraform state mv aws_vpc.prod aws_vpc.prod_v2

# 移除丢失的资源（实际已删除）
terraform state rm aws_instance.missing

# 拉取远程 state 到本地
terraform state pull > terraform.tfstate.backup
```

## 工作流命令

### 完整工作流

```bash
# 1. 初始化（下载 Provider、Module、初始化 Backend）
terraform init

# 2. 格式化配置文件
terraform fmt

# 3. 验证配置语法
terraform validate

# 4. 预览变更（必看！生产前必须 review）
terraform plan -var-file="prod.tfvars"

# 5. 应用变更
terraform apply -var-file="prod.tfvars"

# 6. 确认销毁（测试环境清理）
terraform destroy -var-file="test.tfvars"
```

### 变量传递

```bash
# 命令行变量（优先级最高）
terraform apply -var="environment=prod" -var="enable_multi_az=true"

# 文件变量
terraform apply -var-file="prod.tfvars"

# 自动加载（按优先级）
# terraform.tfvars > terraform.tfvars.json > *.auto.tfvars > *.auto.tfvars.json
```

```hcl
# prod.tfvars
environment        = "prod"
vpc_cidr          = "10.0.0.0/16"
enable_multi_az   = true
instance_type     = "t3.medium"
disk_size         = 100
availability_zones = ["us-east-1a", "us-east-1b", "us-east-1c"]
tags = {
  CostCenter = "engineering"
  Owner      = "ops-team"
}
```

### Import 现有资源

```bash
# 将已存在的 AWS 资源导入到 Terraform 管理
# 1. 先写好配置
resource "aws_vpc" "existing" {
  cidr_block = "10.1.0.0/16"
}

# 2. 执行 import
terraform import aws_vpc.existing vpc-0abcd1234efgh5678

# 生成 import 代码
terraform plan -generate-config-out=generated.tf
```

## 模块生态

### 常用 Module

```hcl
# VPC Module（官方）
module "vpc" {
  source  = "terraform-aws-modules/vpc/aws"
  version = "~> 5.0"

  name = "prod-vpc"
  cidr = "10.0.0.0/16"

  azs             = ["us-east-1a", "us-east-1b", "us-east-1c"]
  private_subnets = ["10.0.1.0/24", "10.0.2.0/24", "10.0.3.0/24"]
  public_subnets  = ["10.0.10.0/24", "10.0.11.0/24", "10.0.12.0/24"]

  enable_nat_gateway     = true
  single_nat_gateway     = false
  enable_dns_hostnames   = true
  enable_dns_support     = true

  tags = {
    Environment = "prod"
  }
}

# RDS Module
module "rds" {
  source  = "terraform-aws-modules/rds/aws"
  version = "~> 6.0"

  identifier = "prod-mysql"

  engine               = "mysql"
  engine_version       = "8.0"
  family               = "mysql8.0"
  major_engine_version = "8.0"

  instance_class    = "db.r6g.large"
  allocated_storage = 100
  storage_encrypted = true

  multi_az               = true
  backup_retention_period = 7
  skip_final_snapshot     = false
  final_snapshot_identifier = "prod-mysql-final-snap"

  db_name  = "appdb"
  username = "admin"
  password = "YourSecurePassword123!"  # 生产使用 secretsmanager

  vpc_security_group_ids = [module.vpc.security_group_ids["default"]]

  tags = {
    Environment = "prod"
  }
}

# EKS Module
module "eks" {
  source  = "terraform-aws-modules/eks/aws"
  version = "~> 19.0"

  cluster_name    = "prod-eks"
  cluster_version = "1.28"

  vpc_id     = module.vpc.vpc_id
  subnet_ids = module.vpc.private_subnets

  eks_managed_node_groups = {
    system = {
      min_size       = 2
      max_size       = 10
      desired_size   = 3
      instance_types = ["t3.medium"]
      capacity_type = "SPOT"
    }
  }

  enable_cluster_creator_admin_permissions = true
}
```

### Terragrunt（DRY 复用）

```yaml
# prod/terraform.tfvars 目录
# terragrunt.hcl
generate "provider" {
  path      = "provider.tf"
  if_exists = "overwrite"
  contents  = <<EOF
provider "aws" {
  region = "us-east-1"
  default_tags {
    tags = {
      Environment = "prod"
      ManagedBy   = "terragrunt"
    }
  }
}
EOF
}

# 远程模块调用
generate "vpc" {
  path      = "vpc.tf"
  if_exists = "overwrite"
  contents  = <<EOF
module "vpc" {
  source = "git::https://github.com/terraform-aws-modules/terraform-aws-vpc.git?ref=v5.0.0"
  # ... 具体配置
}
EOF
}

inputs = {
  environment = "prod"
  # ...
}
```

## CI/CD 集成

### GitHub Actions

```yaml
# .github/workflows/terraform.yml
name: Terraform

on:
  push:
    branches: [main]
    paths: ['terraform/**']
  pull_request:
    branches: [main]

env:
  TF_VERSION: '1.6.6'
  AWS_REGION: 'us-east-1'

jobs:
  terraform:
    name: Terraform Plan
    runs-on: ubuntu-latest

    steps:
      - name: Checkout
        uses: actions/checkout@v4

      - name: Setup Terraform
        uses: hashicorp/setup-terraform@v2
        with:
          terraform_version: ${{ env.TF_VERSION }}

      - name: Configure AWS Credentials
        uses: aws-actions/configure-aws-credentials@v4
        with:
          aws-access-key-id: ${{ secrets.AWS_ACCESS_KEY_ID }}
          aws-secret-access-key: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
          aws-region: ${{ env.AWS_REGION }}

      - name: Terraform Init
        id: init
        working-directory: terraform
        run: |
          terraform init -upgrade

      - name: Terraform Format
        id: fmt
        working-directory: terraform
        run: terraform fmt -check -recursive

      - name: Terraform Validate
        id: validate
        working-directory: terraform
        run: terraform validate

      - name: Terraform Plan
        id: plan
        working-directory: terraform
        run: terraform plan -no-color
        env:
          TF_VAR_environment: prod

      - name: Update PR
        if: github.event_name == 'pull_request'
        uses: actions/github-script@v7
        with:
          script: |
            github.rest.issues.createComment({
              issue_number: context.issue.number,
              owner: context.repo.owner,
              repo: context.repo.repo,
              body: '```\n${{ steps.plan.outputs.stdout }}\n```'
            })

      - name: Terraform Apply
        if: github.ref == 'refs/heads/main' && github.event_name == 'push'
        working-directory: terraform
        run: terraform apply -auto-approve -var-file="prod.tfvars"
```

## 生产最佳实践

### 目录结构

```
terraform/
├── .terraform-version        # 指定 Terraform 版本
├── .terraform.lock.hcl       # 依赖锁定文件（提交到 Git）
├── versions.tf              # Provider 和版本约束
├── provider.tf              # Provider 配置
├── variables.tf             # 变量定义
├── outputs.tf               # 输出定义
├── locals.tf                # 本地变量
├── main.tf                  # 根模块入口
├── terraform.tfvars         # 本地测试变量
├── prod.tfvars              # 生产变量
├── modules/                 # 自定义模块
│   ├── vpc/
│   │   ├── main.tf
│   │   ├── variables.tf
│   │   └── outputs.tf
│   └── eks/
│       └── ...
└── env/
    ├── prod/
    │   ├── main.tf
    │   ├── variables.tf
    │   └── outputs.tf
    └── dev/
        └── ...
```

### 安全实践

```hcl
# 使用 KMS 加密 S3 状态
terraform {
  backend "s3" {
    bucket         = "prod-terraform-state"
    key            = "network/terraform.tfstate"
    region         = "us-east-1"
    encrypt        = true
    kms_key_id     = "arn:aws:kms:us-east-1:123456789012:key/xxxxx"
    dynamodb_table = "terraform-locks"
  }
}

# 敏感变量不提交到 Git
# .gitignore
*.tfvars
*.tfstate
.terraform/
```

### 常见问题

**Q: State 锁等待超时？**
A: 检查是否有其他 terraform 进程在运行，`terraform force-unlock <lock-id>` 仅在确认无并发操作时使用。

**Q: Plan 和 Apply 结果不一致？**
A: 可能是状态被手动修改（外部变更），或存在 dependent 资源未正确声明。先 `terraform plan` 重新对比，必要时 `terraform refresh` 同步状态。

**Q: 大仓规模状态文件性能差？**
A: 使用 `-target` 参数针对特定资源规划；考虑拆分大 State 为多个独立 State；或使用 Terraform Cloud 远程执行。
""",

}

# 页面元信息
PAGE_META = {
    "terraform": {
        "title": "Terraform 自动化",
        "description": "HashiCorp Terraform IaC 工具完整指南：HCL 语法、资源管理、状态管理、模块化与 CI/CD 集成",
        "output_path": "docs/infra/terraform.html",
        "current_path": "/docs/infra/terraform.html",
    },
}
