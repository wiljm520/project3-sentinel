# 敏感数据扫描器 & K8s 资源观测器

基于 AI 增强的敏感数据扫描平台与 Kubernetes 资源预测系统，覆盖数据安全合规与云原生运维两大场景。

## 功能特性

### 子模块一：敏感数据扫描器

- **正则检测**：信用卡号、身份证号、API Key、手机号、邮箱、密码、JWT Token
- **机器学习增强**：基于随机森林的 MLDetector 辅助检测，降低误报率
- **Git 仓库扫描**：递归扫描仓库中的敏感信息
- **数据库扫描**：扫描 MySQL 表中的敏感字段
- **结果处理**：前端页面查看、确认、标记误报
- **持久化存储**：独立 MySQL 容器存储扫描结果

### 子模块二：K8s 资源观测器

- **实时指标采集**：通过 metrics-server 获取 Pod CPU/内存使用率
- **EWMA 预测**：指数加权移动平均预测未来负载趋势
- **扩容告警**：预测负载超过阈值时输出告警并创建 Kubernetes Event
- **模拟模式**：无需 K8s 集群即可本地测试 EWMA 算法

## 技术栈

| 组件            | 技术                          |
|-----------------|-------------------------------|
| 扫描器后端       | FastAPI + Python 3.10+        |
| 扫描器数据库     | MySQL 8.0 (Docker)            |
| 扫描器 ORM       | SQLAlchemy + PyMySQL          |
| 扫描器 ML        | Scikit-learn (RandomForest)   |
| 扫描器前端       | HTML + CSS + JavaScript (原生) |
| 观测器语言       | Go 1.26+                      |
| 观测器 K8s SDK   | client-go + metrics-client    |
| 观测器算法       | EWMA (指数加权移动平均)        |
| 容器化           | Docker Compose (MySQL)        |

## 快速开始

### 前置条件

- Python 3.10+
- Docker & Docker Compose
- Go 1.26+ (仅观测器)
- minikube / kind (仅观测器)    

### 1. 克隆项目

git clone <your-repo-url>
cd project3_sentinel

### 2. 启动 MySQL 容器

docker compose up -d

### 3. 安装 Python 依赖

pip install -r requirements.txt

### 4. 启动扫描器 API

uvicorn scanner.api.main:app --reload --host 0.0.0.0 --port 8002

访问 http://localhost:8002 查看前端页面。

### 5. 启动观测器（本地开发）

确保 minikube 或 kind 集群已运行，并部署测试 Pod：

# 部署测试 Pod（必须设置 CPU request）
kubectl run my-app --image=alpine:3.20 --restart=Never -- sh -c "while true; do :; done"
kubectl patch pod my-app -p '{"spec":{"containers":[{"name":"my-app","resources":{"requests":{"cpu":"100m","memory":"64Mi"}}}]}}'

# 运行观测器
cd observer
go run cmd/main.go

## 使用指南

### 1. 扫描 Git 仓库

curl -X POST "http://localhost:8002/scan/git?repo_url=/path/to/your/repo"

### 2. 扫描数据库表

curl -X POST "http://localhost:8002/scan/database?connection_string=mysql://root:root123@localhost:3308/sentinel&table=users"

### 3. 查看扫描结果

访问 http://localhost:8002 查看前端管理页面，支持：

- 输入 Git 仓库路径或数据库连接字符串进行扫描
- 查看扫描结果（来源、样本、类型、置信度、状态）
- 点击「确认」或「误报」按钮更改结果状态

### 4. 观测器监控

观测器启动后每 10 秒采集一次 Pod 指标，输出预测负载，超过阈值时打印告警并创建 Kubernetes Event：

# 查看观测器日志
[Watcher] Pod=my-app CPU=95.00% 平滑=95.00% 预测=95.00%
[ALERT] Pod my-app 预测负载 95.00% 超过阈值 80%，建议扩容！

# 查看创建的 Event
kubectl get events --field-selector involvedObject.name=my-app

## API 文档

启动扫描器后访问 http://localhost:8002/docs 查看 Swagger 文档。

### 主要端点：

|  方法  |                  路径                     |      说明        |
|--------|-------------------------------------------|------------------|
| POST   | /scan/git?repo_url=                       | 扫描 Git 仓库     |
| POST   | /scan/database?connection_string=&table=  | 扫描数据库表      |
| GET    | /findings                                 | 	获取所有扫描结果 |
| POST   | /findings/{id}/confirm                    | 标记为确认        |
| POST   | /findings/{id}/false-positive             | 	标记为误报       |

## 项目结构

project3_sentinel/

├── docker-compose.yml              # MySQL 容器配置

├── train_model.py                  # 随机森林模型训练脚本

├── test_regex.py                   # 正则模式测试脚本

├── test_repo3/                     # 测试 Git 仓库（含敏感数据）

│   └── config.py

├── scanner/

│   ├── api/

│   │   ├── main.py                 # FastAPI 应用入口

│   │   └── templates/

│   │       └── index.html          # 前端管理页面

│   ├── core/

│   │   ├── scanner.py              # 扫描引擎（正则 + ML）

│   │   └── sensitive_model.pkl     # 训练好的随机森林模型

│   └── models/

│       └── orm.py                  # ORM 模型（SensitiveFinding）

├── observer/

│   ├── cmd/

│   │   └── main.go                 # 观测器入口

│   ├── internal/

│   │   ├── predictor.go            # EWMA 预测器

│   │   ├── metrics.go              # 指标获取（真实 + 模拟）

│   │   └── watcher.go              # 监控循环 + Event 创建

│   ├── go.mod

│   ├── go.sum

│   └── Dockerfile                  # 容器化构建文件

└── venv/                           # Python 虚拟环境（不提交 Git）

## 截图

### 扫描器前端

![Scanner UI](docs/screenshots/scanner-ui.png)

### 观测器日志

![Observer Logs](docs/screenshots/observer-logs.png)