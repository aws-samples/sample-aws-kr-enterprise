# AgentCore Agent Builder Platform Demo

> [AWS Bedrock AgentCore](https://aws.amazon.com/bedrock/agentcore/) 기반 엔터프라이즈 AI 에이전트 관리 플랫폼의 레퍼런스 아키텍처입니다.

[한국어](#개요) | [English](#overview)

---

## 개요

이 샘플은 운영 클라우드 환경에서 AI 에이전트를 **개발하지 않고 조립**해서 사용할 수 있는 플랫폼을 어떻게 구성하는지 보여줍니다. 한 명의 엔지니어가 자기 도구를 만드는 단계를 넘어, **10명 이상의 클라우드 운영 조직**이 에이전트를 자산으로 공유·운영하기 시작할 때 필요한 구조입니다.

<table>
  <tr>
    <td width="50%"><img src="docs/images/demo-01-dashboard.png" alt="Dashboard"/><br/><sub><b>Dashboard</b> — Agent / Runtime / Gateway / MCP Tool 자산을 한 화면에서 관리</sub></td>
    <td width="50%"><img src="docs/images/demo-02-builder.png" alt="Agent Builder"/><br/><sub><b>Agent Builder</b> — 요구사항을 입력하면 Context Boundary, Gateway, Delegation까지 단계별로 조립</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/images/demo-03-agents.png" alt="Agent Registry"/><br/><sub><b>Agent Registry</b> — 조직 단위로 등록된 Agent를 카드로 확인하고 Playground/Design으로 진입</sub></td>
    <td width="50%"><img src="docs/images/demo-04-traces.png" alt="Trace Viewer"/><br/><sub><b>Trace Viewer</b> — Supervisor → Domain Agent → MCP Tool 호출까지 OTEL/X-Ray 스팬 워터폴로 추적</sub></td>
  </tr>
</table>

**주요 기능**

- **AI 에이전트 생성/관리** — 웹 UI에서 에이전트 워크플로우를 시각적으로 설계하고 카드(Card) 단위로 등록
- **MCP 도구 연결** — 8개 도메인에 걸친 19개 MCP Lambda 도구를 Gateway를 통해 재사용 가능한 부품으로 제공
- **실시간 관측성** — X-Ray 분산 트레이싱, CloudWatch 로그, OTEL 스팬으로 에이전트 호출 흐름 가시화
- **자동 인시던트 대응** — CloudWatch 알람 → EventBridge → RCA 에이전트 자동 실행 → S3 보고서 저장

## 아키텍처

![Architecture](docs/images/architecture.png)

> 다이어그램 소스: [`docs/images/architecture.drawio`](docs/images/architecture.drawio) (draw.io / diagrams.net)

## 빠른 시작

```bash
# 1. 클론
git clone https://github.com/aws-samples/sample-aws-kr-enterprise.git
cd ai-ml/agentcore-agent-builder-platform-demo

# 2. 환경변수 설정
export AWS_REGION=us-west-2
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)

# 3. 접속을 허용할 공인 IP 설정 (필수, 설정하지 않으면 배포가 실패합니다)
export TF_VAR_allowed_source_ips="[\"$(curl -s https://checkip.amazonaws.com)/32\"]"

# 4. 전체 배포 (약 15분, custom domain 없이 CloudFront 기본 도메인 사용)
./scripts/deploy-all.sh
```

> `deploy-all.sh`가 완료되면 웹 UI에서 Agent 정의 → Deploy → Playground 테스트까지 가능합니다.
>
> 📘 **Agent 생성·배포 가이드**: 웹 UI에서 Agent를 만들고 배포·테스트하는 단계별 절차는 [`docs/agent-builder-guide.md`](docs/agent-builder-guide.md)를 참고하세요.

## 배포 단계 (deploy-all.sh)

| Phase | 내용 | 소요 시간 |
|-------|------|-----------|
| 1 | **Terraform Apply** — VPC, ECR, DynamoDB, ECS, CloudFront, CodeBuild 등 ~70 리소스 생성 | ~5분 |
| 2 | **Container Image Build** — CodeBuild로 4개 이미지 빌드 후 ECR push | ~5분 |
| 3 | **Seed Data** — DynamoDB에 에이전트 메타데이터, 게이트웨이 설정 시드 | ~10초 |
| 4 | **ECS Redeployment** — 새 이미지로 platform-api, frontend 서비스 재시작 | ~3분 |
| 5 | **AgentCore Agents** — AgentCore Runtime 등록 (Preview API) | ~2분 |
| 6 | **MCP Gateways** — 8개 Lambda 기반 MCP Gateway 연결 | ~1분 |
| 7 | **MCP Lambda Tools** — 19개 Lambda 기반 MCP 도구 배포 | ~2분 |
| 8 | **Gateway Targets** — 8개 Gateway에 도구 target 등록 | ~1분 |

> **참고:** Phase 5~8이 없어도 웹 UI는 정상적으로 뜹니다. 다만 에이전트가 **실제 MCP 도구를 호출하는 모습**을 보려면 Phase 7(도구 배포)과 Phase 8(target 등록)까지 완료해야 합니다.
>
> **Cross-account:** 기본값은 배포 계정 내에서 동작합니다. cross-account 진단이 필요하면 대상 계정에 `AWSopsReadOnlyRole`을 별도로 setup 하세요.

### Agent Deploy 동작 원리

```
[Phase 2: CodeBuild] → ECR에 base-image push
                              ↓
[Phase 4: ECS 재배포] → platform-api에 BASE_IMAGE_URI 환경변수 주입
                              ↓
[웹 UI: Deploy Agent 클릭] → API가 BASE_IMAGE_URI로 AgentCore Runtime 생성
                              ↓
[AgentCore] → ECR에서 이미지 pull → Runtime READY → Playground 사용 가능
```

> **중요:** Phase 2(이미지 빌드)가 완료되어야 웹 UI의 "Deploy Agent" 기능이 정상 동작합니다.
> ECR에 이미지가 없으면 AgentCore가 이미지를 pull할 수 없어 배포에 실패합니다.

## 사전 준비물

- Bedrock AgentCore 사용 가능한 AWS 계정
- 배포자 자격증명은 **Admin/PowerUser급 권한** 필요 — Terraform(VPC/IAM/ECS 생성)에 더해, Phase 7에서 Lambda 실행 role을 자동 생성하기 위한 `iam:CreateRole` / `iam:AttachRolePolicy` 권한 포함
- Terraform >= 1.5.0
- Node.js >= 18
- **Python 3.11+ 와 boto3** (`pip install boto3`) — Phase 8(`register-gateway-targets.py`)을 비롯한 여러 단계가 `import boto3`로 python3를 실행합니다. boto3가 없으면 Phase 8에서 배포가 실패합니다
- AWS CLI v2
- **Bedrock foundation-model 액세스** (`AWS_REGION`에서 활성화) — 에이전트용 **Claude Sonnet**(`global.anthropic.claude-sonnet-4-6`)과 Agent Builder가 사용하는 **Claude Opus**(`global.anthropic.claude-opus-4-6-v1`) 모두 필요합니다. 모델 액세스가 없으면 배포는 성공해도 Playground와 Builder가 호출 시점에 실패합니다
- (로컬 Docker 불필요) 컨테이너 이미지는 Phase 2에서 **CodeBuild**가 클라우드에서 빌드합니다
- (선택) custom domain을 사용하려면 ACM wildcard 인증서 + Route53 hosted zone

### CloudWatch Transaction Search (Trace Viewer)

Trace Viewer에 데이터가 표시되려면 **CloudWatch Transaction Search**가 활성화되어 있어야 합니다. 신규 terraform `observability` 모듈이 이를 자동으로 활성화합니다(`aws/spans` 로그 그룹 + X-Ray trace-segment 대상 설정). 해당 모듈 없이 배포하는 경우 아래 4개 명령으로 수동 활성화하세요:

```bash
aws logs create-log-group --log-group-name aws/spans 2>/dev/null || true
# 'TransactionSearchAccess' CloudWatch Logs 리소스 정책을 추가합니다:
# xray.amazonaws.com 에 aws/spans:* 및 /aws/application-signals/data:* 에 대한
# logs:PutLogEvents 를 허용하고, aws:SourceArn(ArnLike arn:aws:xray:<region>:<acct>:*)
# 과 aws:SourceAccount 조건을 지정한 뒤:
aws xray update-trace-segment-destination --destination CloudWatchLogs --region <region>
aws xray update-indexing-rule --name Default --rule '{"Probabilistic":{"DesiredSamplingPercentage":100}}' --region <region>
```

## 기술 스택

| 계층 | 기술 |
|------|------|
| Frontend | Next.js 14, Tailwind CSS |
| Backend API | FastAPI (Python) |
| Agent Runtime | Strands SDK on Bedrock AgentCore |
| MCP Tools | 19 MCP Lambda tools across 8 domains (Python) |
| Compute | ECS Fargate |
| CDN/Auth | CloudFront + Cognito |
| Data | DynamoDB, S3 |
| Build | CodeBuild (x86 + arm64) |
| IaC | Terraform (9 modules) |
| Observability | X-Ray, CloudWatch, OTEL |

## 환경변수

| Variable | Required | 설명 |
|----------|----------|-------|
| `AWS_REGION` | Yes | AWS 리전 (e.g. us-west-2) |
| `ACCOUNT_ID` | Yes | 12자리 AWS Account ID |
| `TF_VAR_allowed_source_ips` | Yes | CloudFront 접속을 허용할 공인 IPv4 CIDR 목록 (e.g. `["203.0.113.10/32"]`). `iac/envs/dev/variables.tf`에서 직접 수정해도 됩니다 |
| `DOMAIN_NAME` | No | Route53 hosted zone 도메인 (비우면 CloudFront 기본 도메인) |
| `PROJECT_PREFIX` | No | 리소스 prefix (default: aiops-v2-dev) |

## 배포되는 리소스

전체 `terraform apply` + 이미지 빌드 시 생성되는 주요 리소스:

| 모듈 | 리소스 | 수량 |
|------|--------|------|
| network | VPC, 4 Subnets, NAT GW, VPC Endpoints | ~15 |
| data | DynamoDB (2 tables), S3 bucket | 3 |
| auth | Cognito User Pool + Client | 2 |
| registry | ECR Repositories | 4 |
| iam | IAM Roles (ECS, AgentCore, Platform API, CodeBuild) | 4 |
| compute | ECS Cluster, 2 Services, ALB, EventBridge Rule | ~12 |
| cdn | CloudFront Distribution, VPC Origin | ~5 |
| build | CodeBuild Projects (x86, arm64), S3 source bucket | 4 |
| **Total** | | **~70** |

## IAM / 최소 권한 참고

IAM role은 `bedrock-agentcore:*` 와일드카드 대신 **명시적인 bedrock-agentcore 액션 목록**으로 최소 권한을 구성합니다:

- **platform-api task role** — runtime CRUD(`CreateAgentRuntime`/`CreateAgentRuntimeEndpoint`/`GetAgentRuntime`/`GetAgentRuntimeEndpoint`/`ListAgentRuntimes`/`DeleteAgentRuntime`/`InvokeAgentRuntime`) + `CreateWorkloadIdentity`/`GetWorkloadIdentity`/`UpdateWorkloadIdentity`/`DeleteWorkloadIdentity`/`ListWorkloadIdentities`(Agent Builder에서 에이전트를 deploy할 때 workload identity가 생성됨) + gateway `ListGateways`/`ListGatewayTargets`/`GetGateway`.
- **agentcore runtime role** — invoke(`InvokeAgentRuntime`/`GetAgentRuntime`) 외에, 런타임이 gateway 이름→id를 해석하기 위해 `ListGateways`/`GetGateway`/`ListGatewayTargets` 필요. MCP Gateway는 `AWS_IAM` 인증이므로 호출에 `InvokeGateway`도 필요.
- **agentcore report role** — report agent 전용. 리포트 서명 키 읽기와 reports bucket 쓰기 권한은 이 role에만 있음.

> **확장 시 주의:** Memory, gateway/target 쓰기(write), CodeInterpreter, Browser, runtime Update/tagging 등 **다른 bedrock-agentcore API**를 호출하는 기능을 추가하면 이 정책들도 함께 확장해야 합니다. 넓은 `bedrock-agentcore:*` 하나면 모두 커버되지만, 여기서는 의도적으로 피했습니다. 현재 **부여되지 않은** 대표 액션(추가 필요 시 참고):
> ```
> # not currently granted — add when you enable the corresponding feature:
> #   bedrock-agentcore:CreateMemory / GetMemory / ...          (Memory)
> #   bedrock-agentcore:CreateGateway / UpdateGateway /
> #       CreateGatewayTarget / UpdateGatewayTarget / ...        (gateway/target write)
> #   bedrock-agentcore:*CodeInterpreter* / *Browser*            (CodeInterpreter, Browser)
> #   bedrock-agentcore:UpdateAgentRuntime / TagResource / ...   (runtime Update/tagging)
> ```

## 이미지 빌드

컨테이너 이미지는 CodeBuild를 통해 빌드됩니다:

| 이미지 | 아키텍처 | 용도 |
|--------|----------|------|
| `platform-api` | amd64 | ECS Fargate — FastAPI backend |
| `frontend` | amd64 | ECS Fargate — Next.js UI |
| `base-image` | arm64 | AgentCore Runtime — Strands agent |
| `report-image` | arm64 | AgentCore Runtime — Report generation |

```bash
# 이미지만 별도 빌드 (Terraform apply 이후)
./scripts/build-images.sh
```

## 폴더 구조

```
agentcore-agent-builder-platform-demo/
├── README.md
├── code/
│   ├── buildspec-x86.yml    # CodeBuild — amd64 images
│   ├── buildspec-arm64.yml  # CodeBuild — arm64 images
│   ├── control-plane/
│   │   ├── api/           # FastAPI — Platform API
│   │   └── ui/            # Next.js 14 — Platform UI
│   ├── agent-runtime/     # Strands SDK Base Image
│   └── tools/             # 19 MCP Lambda 도구 + cross_account.py
├── docs/
│   └── iam-policies/      # Lambda 실행 role IAM 정책 문서 (가이드 + JSON)
├── iac/
│   ├── modules/           # 9개 Terraform 모듈
│   │   ├── network/       # VPC, Subnets, NAT, VPC Endpoints
│   │   ├── data/          # DynamoDB, S3
│   │   ├── auth/          # Cognito
│   │   ├── registry/      # ECR
│   │   ├── iam/           # IAM Roles
│   │   ├── compute/       # ECS Fargate, ALB, EventBridge
│   │   ├── cdn/           # CloudFront, Route53
│   │   ├── build/         # CodeBuild (x86 + arm64)
│   │   └── observability/ # CloudWatch Transaction Search (Trace Viewer)
│   └── envs/dev/          # Root module (환경 설정)
└── scripts/
    ├── deploy-all.sh          # 한 번에 전체 배포
    ├── build-images.sh        # CodeBuild 이미지 빌드 실행
    ├── deploy-agents.sh       # AgentCore 에이전트 등록
    ├── deploy-gateways.sh     # MCP Gateway 설정
    ├── deploy-lambda-tools.sh # 19개 MCP Lambda 도구 배포 (IAM role 생성 포함)
    ├── seed-dynamodb.sh       # 초기 데이터 시드
    └── register-gateway-targets.py
```

## 정리 (리소스 삭제)

```bash
# 1. AgentCore Runtime 삭제 (수동 — API 호출)
# deploy-agents.sh에서 등록한 runtime을 삭제합니다
# (현재 AgentCore Preview에서는 콘솔 또는 CLI로 삭제)

# 2. 인프라 전체 삭제
cd iac/envs/dev
terraform destroy -auto-approve

# 3. (선택) ECR에 남은 이미지 삭제 확인
# terraform destroy 시 force_delete=true로 ECR 이미지도 함께 삭제됨
```

> ⚠️ **비용 주의**: NAT Gateway, ALB, ECS Fargate, CloudFront, VPC Endpoints는 시간당 과금됩니다.
> 데모 완료 후 반드시 `terraform destroy`를 실행하세요.

## 보안

이 샘플은 참고용입니다. 실제 환경에 적용하기 전에 보안 검토를 하세요.

- **접속 IP 제한:** CloudFront는 `allowed_source_ips`에 적은 IP만 허용합니다. 설정하지 않으면 배포가 실패합니다.
- **사용자:** 가입 기능이 없습니다. 관리자가 Cognito에서 사용자를 만듭니다.
- **권한:** `platform-admins` 그룹만 agent를 생성, 수정, 삭제, 배포할 수 있습니다. 로그인한 사용자는 모든 agent와 세션을 볼 수 있습니다.
- **MCP Gateway:** IAM 인증이 필요합니다.

### 이전 버전을 배포했다면

이전 버전은 누구나 가입할 수 있고 MCP Gateway에 인증이 없습니다. 재배포만으로는 모두 고쳐지지 않습니다.

1. `allowed_source_ips`를 설정하고 `terraform apply`를 실행합니다.
2. Cognito에서 모르는 사용자를 삭제하고, 관리자를 `platform-admins` 그룹에 넣습니다.
3. 모르는 agent를 삭제합니다.
4. 이미지를 다시 빌드한 뒤, 기존 AgentCore runtime과 DynamoDB의 `RUNTIME` 항목을 삭제하고 `deploy-agents.sh`를 실행합니다. 기존 runtime은 새 이미지와 role로 갱신되지 않습니다.
5. 기존 `awsops-*` gateway와 target을 삭제하고 `deploy-gateways.sh`와 `register-gateway-targets.py`를 실행합니다.
6. 리포트 서명 키를 교체합니다: `terraform apply -replace=module.cdn.tls_private_key.reports_signing`

## 참고

- [AWS Bedrock AgentCore Documentation](https://docs.aws.amazon.com/bedrock/latest/userguide/agentcore.html)
- [Strands SDK](https://github.com/strands-agents/sdk-python)
- [Model Context Protocol (MCP)](https://modelcontextprotocol.io/)

---

## Overview

This sample demonstrates how to build a full-stack agent management platform that lets a 10+ engineer cloud-ops organization **assemble** agents instead of writing each one from scratch.

<table>
  <tr>
    <td width="50%"><img src="docs/images/demo-01-dashboard.png" alt="Dashboard"/><br/><sub><b>Dashboard</b> — Manage Agent / Runtime / Gateway / MCP Tool inventory at a glance</sub></td>
    <td width="50%"><img src="docs/images/demo-02-builder.png" alt="Agent Builder"/><br/><sub><b>Agent Builder</b> — Assemble Context Boundary, Gateway, and Delegation step by step from requirements</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/images/demo-03-agents.png" alt="Agent Registry"/><br/><sub><b>Agent Registry</b> — Browse organization-wide agents as cards; enter Playground/Design</sub></td>
    <td width="50%"><img src="docs/images/demo-04-traces.png" alt="Trace Viewer"/><br/><sub><b>Trace Viewer</b> — Trace Supervisor → Domain Agent → MCP Tool calls as an OTEL/X-Ray span waterfall</sub></td>
  </tr>
</table>

**Key Features**

- **Creates & manages AI agents** through a web-based UI with visual workflow design
- **Connects agents to tools** via MCP (Model Context Protocol) Gateways backed by Lambda functions
- **Provides real-time observability** — traces, logs, and metrics for agent execution
- **Automates incident response** — CloudWatch Alarms trigger agent-driven RCA (Root Cause Analysis)

## Architecture

![Architecture](docs/images/architecture.png)

> Diagram source: [`docs/images/architecture.drawio`](docs/images/architecture.drawio) (draw.io / diagrams.net)

## Project Structure

```
agentcore-agent-builder-platform-demo/
├── README.md
├── code/
│   ├── buildspec-x86.yml    # CodeBuild — amd64 images
│   ├── buildspec-arm64.yml  # CodeBuild — arm64 images
│   ├── control-plane/
│   │   ├── api/           # FastAPI — Platform API
│   │   └── ui/            # Next.js 14 — Platform UI
│   ├── agent-runtime/     # Strands SDK Base Image
│   └── tools/             # 19 MCP Lambda tools + cross_account.py
├── docs/
│   └── iam-policies/      # Lambda execution role IAM policy docs (guide + JSON)
├── iac/
│   ├── modules/           # 9 Terraform modules
│   │   ├── network/       # VPC, Subnets, NAT, VPC Endpoints
│   │   ├── data/          # DynamoDB, S3
│   │   ├── auth/          # Cognito
│   │   ├── registry/      # ECR
│   │   ├── iam/           # IAM Roles
│   │   ├── compute/       # ECS Fargate, ALB, EventBridge
│   │   ├── cdn/           # CloudFront, Route53
│   │   ├── build/         # CodeBuild (x86 + arm64)
│   │   └── observability/ # CloudWatch Transaction Search (Trace Viewer)
│   └── envs/dev/          # Root module (environment config)
└── scripts/
    ├── deploy-all.sh          # One-shot full deployment
    ├── build-images.sh        # CodeBuild image build trigger
    ├── deploy-agents.sh       # AgentCore agent registration
    ├── deploy-gateways.sh     # MCP Gateway setup
    ├── deploy-lambda-tools.sh # Deploys 19 MCP Lambda tools (creates IAM role)
    ├── seed-dynamodb.sh       # Initial data seeding
    └── register-gateway-targets.py
```

## Prerequisites

- AWS Account with Bedrock AgentCore access
- Deployer credentials with **Admin/PowerUser-level permissions** — beyond Terraform (VPC/IAM/ECS), Phase 7 auto-creates the Lambda execution role, requiring `iam:CreateRole` / `iam:AttachRolePolicy`
- Terraform >= 1.5.0
- Node.js >= 18
- **Python 3.11+ with boto3** (`pip install boto3`) — Phase 8 (`register-gateway-targets.py`) and other phases run python3 with `import boto3`; deploy fails at Phase 8 without it
- AWS CLI v2 configured
- **Bedrock foundation-model access enabled in `AWS_REGION`** — both **Claude Sonnet** (agents, `global.anthropic.claude-sonnet-4-6`) and **Claude Opus** (`global.anthropic.claude-opus-4-6-v1`, used by Agent Builder). Without model access, the Playground and Builder fail at invocation time even though deploy succeeds
- (No local Docker required) container images are built in the cloud by **CodeBuild** in Phase 2
- (Optional) ACM wildcard certificate + Route53 hosted zone for custom domain

### CloudWatch Transaction Search (Trace Viewer)

The Trace Viewer needs **CloudWatch Transaction Search** enabled to show data. A new terraform `observability` module enables it automatically (`aws/spans` log group + X-Ray trace-segment destination). If deploying without that module, enable it manually with these 4 commands:

```bash
aws logs create-log-group --log-group-name aws/spans 2>/dev/null || true
# put a CloudWatch Logs resource policy 'TransactionSearchAccess' allowing
# xray.amazonaws.com logs:PutLogEvents on aws/spans:* and
# /aws/application-signals/data:* with aws:SourceArn (ArnLike arn:aws:xray:<region>:<acct>:*)
# and aws:SourceAccount conditions, then:
aws xray update-trace-segment-destination --destination CloudWatchLogs --region <region>
aws xray update-indexing-rule --name Default --rule '{"Probabilistic":{"DesiredSamplingPercentage":100}}' --region <region>
```

## Quick Start

```bash
# 1. Clone
git clone https://github.com/aws-samples/sample-aws-kr-enterprise.git
cd ai-ml/agentcore-agent-builder-platform-demo

# 2. Set required environment variables
export AWS_REGION=us-west-2
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)

# 3. Set the public IP allowed to connect (required; the deploy fails without it)
export TF_VAR_allowed_source_ips="[\"$(curl -s https://checkip.amazonaws.com)/32\"]"

# 4. Deploy everything (uses CloudFront default domain — no custom domain needed)
./scripts/deploy-all.sh
```

> Once `deploy-all.sh` completes, you can define agents, deploy them, and test via the Playground — all from the web UI.
>
> 📘 **Agent Build & Deploy Guide**: for a step-by-step walkthrough of creating, deploying, and testing an agent in the web UI, see [`docs/agent-builder-guide.md`](docs/agent-builder-guide.md).

## Deployment Phases (deploy-all.sh)

| Phase | Description | Duration |
|-------|-------------|----------|
| 1 | **Terraform Apply** — Provisions ~70 resources (VPC, ECR, DynamoDB, ECS, CloudFront, CodeBuild) | ~5 min |
| 2 | **Container Image Build** — Builds 4 images via CodeBuild, pushes to ECR | ~5 min |
| 3 | **Seed Data** — Populates DynamoDB with agent metadata and gateway configs | ~10 sec |
| 4 | **ECS Redeployment** — Restarts platform-api and frontend with new images | ~3 min |
| 5 | **AgentCore Agents** — Registers agent runtimes (Preview API) | ~2 min |
| 6 | **MCP Gateways** — Configures 8 Lambda-backed MCP Gateways | ~1 min |
| 7 | **MCP Lambda Tools** — Deploys 19 Lambda-backed MCP tools | ~2 min |
| 8 | **Gateway Targets** — Registers tool targets on the 8 gateways | ~1 min |

> **Note:** The web UI comes up fine even without Phases 5–8. However, to see agents make **real MCP tool calls**, you need to complete Phase 7 (tool deployment) and Phase 8 (target registration).
>
> **Cross-account:** Defaults to operating within the deployment account. For cross-account diagnostics, set up an `AWSopsReadOnlyRole` separately in the target account.

### How Agent Deploy Works

```
[Phase 2: CodeBuild] → Pushes base-image to ECR
                              ↓
[Phase 4: ECS Redeploy] → Injects BASE_IMAGE_URI env var into platform-api
                              ↓
[Web UI: Deploy Agent] → API calls AgentCore with BASE_IMAGE_URI
                              ↓
[AgentCore] → Pulls image from ECR → Runtime READY → Playground available
```

> **Important:** Phase 2 (image build) must complete for the web UI's "Deploy Agent" to work.
> If ECR is empty, AgentCore cannot pull the image and deployment fails.

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `AWS_REGION` | Yes | AWS region (e.g. us-west-2) |
| `ACCOUNT_ID` | Yes | 12-digit AWS Account ID |
| `TF_VAR_allowed_source_ips` | Yes | Public IPv4 CIDRs allowed to reach CloudFront (e.g. `["203.0.113.10/32"]`). You can edit `iac/envs/dev/variables.tf` instead |
| `DOMAIN_NAME` | No | Route53 hosted zone domain (empty = CloudFront default domain) |
| `PROJECT_PREFIX` | No | Resource prefix (default: aiops-v2-dev) |

## Key Features

### Agent Builder UI
- Visual agent workflow designer
- Real-time chat playground for testing agents
- Agent status monitoring dashboard

### MCP Gateway Integration
- 19 MCP Lambda tools across 8 domains — extendable with additional Lambda-backed MCP tools
- Lambda-based tool execution
- Cross-account resource access support (defaults to single-account; use `AWSopsReadOnlyRole` for cross-account)

### Observability
- X-Ray distributed tracing for agent invocations
- CloudWatch Logs with structured spans
- Real-time metrics dashboard

### Container Image Build
- CodeBuild-based multi-architecture builds (x86 for ECS, arm64 for AgentCore)
- Automated via `scripts/build-images.sh` after Terraform apply
- Builds 4 images: `platform-api`, `frontend`, `base-image`, `report-image`

### Automated Incident Response
- EventBridge rule captures CloudWatch Alarm state changes
- Automatically triggers incident RCA agent
- Generates structured reports saved to S3

## IAM / Least-Privilege Note

The IAM roles use **explicit bedrock-agentcore action lists** for least privilege instead of a broad `bedrock-agentcore:*`:

- **platform-api task role** — runtime CRUD (`CreateAgentRuntime`/`CreateAgentRuntimeEndpoint`/`GetAgentRuntime`/`GetAgentRuntimeEndpoint`/`ListAgentRuntimes`/`DeleteAgentRuntime`/`InvokeAgentRuntime`) + `CreateWorkloadIdentity`/`GetWorkloadIdentity`/`UpdateWorkloadIdentity`/`DeleteWorkloadIdentity`/`ListWorkloadIdentities` (deploying an agent from Agent Builder creates a workload identity) + gateway `ListGateways`/`ListGatewayTargets`/`GetGateway`.
- **agentcore runtime role** — besides invoke (`InvokeAgentRuntime`/`GetAgentRuntime`), it needs `ListGateways`/`GetGateway`/`ListGatewayTargets` because the runtime resolves a gateway name → id. MCP Gateways use `AWS_IAM` authorization, so it also needs `InvokeGateway`.
- **agentcore report role** — used only by the report agent. It alone can read the report signing key and write to the reports bucket.

> **When extending:** if you add features that call **other bedrock-agentcore APIs** (Memory, gateway/target write, CodeInterpreter, Browser, runtime Update/tagging), you must extend these policies. A broad `bedrock-agentcore:*` would cover them but is intentionally avoided here. Actions **not currently granted** (add them when you enable the corresponding feature):
> ```
> # not currently granted — add when you enable the corresponding feature:
> #   bedrock-agentcore:CreateMemory / GetMemory / ...          (Memory)
> #   bedrock-agentcore:CreateGateway / UpdateGateway /
> #       CreateGatewayTarget / UpdateGatewayTarget / ...        (gateway/target write)
> #   bedrock-agentcore:*CodeInterpreter* / *Browser*            (CodeInterpreter, Browser)
> #   bedrock-agentcore:UpdateAgentRuntime / TagResource / ...   (runtime Update/tagging)
> ```

## Cleanup

```bash
# 1. Delete AgentCore Runtimes (manual — API call)
# Remove runtimes registered by deploy-agents.sh
# (Use console or CLI during AgentCore Preview)

# 2. Destroy all infrastructure
cd iac/envs/dev
terraform destroy -auto-approve

# 3. (Optional) Verify ECR images are removed
# ECR repos have force_delete=true so images are removed with terraform destroy
```

> ⚠️ **Cost Warning**: NAT Gateway, ALB, ECS Fargate, CloudFront, and VPC Endpoints incur hourly charges.
> Always run `terraform destroy` after completing the demo.

## Security

This sample is a reference. Review its security before using it in a real environment.

- **Source IP allowlist:** CloudFront only accepts the addresses in `allowed_source_ips`. The deploy fails until it is set.
- **Users:** there is no sign-up. An administrator creates users in Cognito.
- **Permissions:** only the `platform-admins` group can create, change, delete or deploy agents. Every signed-in user can view all agents and sessions.
- **MCP Gateways:** callers need IAM authentication.

### If you deployed an earlier version

Earlier versions allow anyone to sign up and create MCP Gateways without authentication. Redeploying alone does not fix everything.

1. Set `allowed_source_ips` and run `terraform apply`.
2. Delete unknown users in Cognito and add administrators to the `platform-admins` group.
3. Delete unknown agents.
4. Rebuild the images, then delete the existing AgentCore runtimes and their `RUNTIME` items in DynamoDB and run `deploy-agents.sh`. Existing runtimes do not pick up the new image or role.
5. Delete the existing `awsops-*` gateways and their targets, then run `deploy-gateways.sh` and `register-gateway-targets.py`.
6. Rotate the report signing key: `terraform apply -replace=module.cdn.tls_private_key.reports_signing`

See [CONTRIBUTING](../../CONTRIBUTING.md) for security issue reporting.

## License

This project is licensed under the MIT-0 License. See the [LICENSE](../../LICENSE) file.
