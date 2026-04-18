# 部署文档

本文档详细介绍数据格式治理系统的部署方式和配置管理。

## 目录

1. [环境要求](#环境要求)
2. [本地部署](#本地部署)
3. [Docker部署](#docker部署)
4. [分布式部署](#分布式部署)
5. [配置管理](#配置管理)
6. [验证部署](#验证部署)
7. [维护更新](#维护更新)

## 环境要求

### 硬件要求

#### 开发环境

| 资源 | 最低要求 | 推荐配置 |
|------|---------|---------|
| CPU | 4核 | 8核 |
| 内存 | 8GB | 16GB |
| 磁盘 | 50GB | 100GB |
| 网络 | 100Mbps | 1Gbps |

#### 生产环境

| 资源 | 最低要求 | 推荐配置 |
|------|---------|---------|
| CPU | 8核 | 16核+ |
| 内存 | 16GB | 32GB+ |
| 磁盘 | 200GB | 1TB+ SSD |
| 网络 | 1Gbps | 10Gbps |

### 软件要求

#### 必需软件

- Python 3.7+
- Git
- Docker (用于监控组件)

#### 可选软件

- NVIDIA GPU驱动 (用于GPU加速)
- Docker Compose (用于编排)
- Kubernetes (用于生产环境编排)

## 本地部署

### 1. 克隆代码仓库

```bash
git clone <repository-url>
cd data-format-governance
```

### 2. 创建虚拟环境

```bash
# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows
venv\Scripts\activate

# Linux/macOS
source venv/bin/activate
```

### 3. 安装依赖

```bash
# 安装核心依赖
pip install paddlepaddle opencv-python pypdf2 lxml spacy nltk jsonschema ray pandas numpy

# 安装开发依赖
pip install pytest black flake8

# 安装监控依赖
pip install prometheus_client psutil
```

### 4. 下载NLP模型

```bash
# 下载spaCy中文模型
python -m spacy download zh_core_web_sm
```

### 5. 配置环境

```bash
# 复制配置模板
cp config/config.yaml.example config/config.yaml

# 编辑配置文件
vim config/config.yaml
```

### 6. 验证安装

```bash
# 运行测试
pytest tests/ -v

# 运行示例
python pipeline.py data/input/sample.txt data/output/
```

## Docker部署

### 1. 构建Docker镜像

```bash
# 构建主应用镜像
docker build -t data-format-governance:latest .

# 构建监控镜像（可选）
docker build -t data-format-governance-monitor:latest ./monitoring
```

### 2. 使用Docker Compose启动

```bash
# 启动所有服务
docker-compose up -d

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f
```

### 3. 服务访问地址

| 服务 | 地址 | 说明 |
|------|------|------|
| 主应用 | localhost:8000 | 指标暴露端点 |
| Prometheus | localhost:9090 | 指标收集 |
| Grafana | localhost:3000 | 可视化面板 |
| Alertmanager | localhost:9093 | 告警管理 |
| Kibana | localhost:5601 | 日志分析 |

### 4. 停止服务

```bash
# 停止所有服务
docker-compose down

# 停止并删除数据卷
docker-compose down -v
```

## 分布式部署

### 1. Ray集群部署

#### Head节点配置

```bash
# 启动Ray head节点
ray start --head --port=6379 --redis-password=your-password

# 设置环境变量
export RAY_ADDRESS=ray://localhost:6379
```

#### Worker节点配置

```bash
# 启动Ray worker节点
ray start --address='ray://head-ip:6379' --redis-password=your-password
```

### 2. 使用Kubernetes部署

#### 部署清单

```yaml
# deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: data-format-governance
spec:
  replicas: 3
  selector:
    matchLabels:
      app: data-format-governance
  template:
    metadata:
      labels:
        app: data-format-governance
    spec:
      containers:
      - name: app
        image: data-format-governance:latest
        ports:
        - containerPort: 8000
        resources:
          limits:
            memory: "16Gi"
            cpu: "8"
          requests:
            memory: "8Gi"
            cpu: "4"
```

#### 部署命令

```bash
# 应用部署清单
kubectl apply -f deployment.yaml

# 查看部署状态
kubectl get pods -l app=data-format-governance

# 查看日志
kubectl logs -l app=data-format-governance
```

### 3. 负载均衡配置

```yaml
# service.yaml
apiVersion: v1
kind: Service
metadata:
  name: data-format-governance
spec:
  selector:
    app: data-format-governance
  ports:
  - port: 80
    targetPort: 8000
  type: LoadBalancer
```

## 配置管理

### 1. 配置文件结构

```
config/
├── config.yaml           # 主配置文件
├── prometheus.yml        # Prometheus配置
├── alertmanager.yml      # Alertmanager配置
└── logstash.conf        # Logstash配置
```

### 2. 主配置文件

```yaml
# config.yaml
app:
  name: data-format-governance
  version: 0.1.0
  debug: false

pipeline:
  batch_size: 100
  timeout: 300
  retry: 3

ocr:
  engine: paddleocr
  lang: ch
  use_gpu: false

processing:
  min_length: 50
  max_length: 10000
  max_toxicity: 0

ray:
  num_workers: 4
  address: ray://localhost:6379

monitoring:
  enabled: true
  port: 8000
```

### 3. 环境变量配置

| 变量名 | 说明 | 默认值 |
|-------|------|-------|
| APP_DEBUG | 调试模式 | false |
| RAY_ADDRESS | Ray集群地址 | ray://localhost:6379 |
| LOG_LEVEL | 日志级别 | INFO |
| CONFIG_PATH | 配置文件路径 | config/config.yaml |

### 4. 敏感配置管理

#### 使用环境变量

```bash
# 设置敏感变量
export DB_PASSWORD=your-password
export API_KEY=your-api-key
```

#### 使用Kubernetes Secret

```yaml
# secret.yaml
apiVersion: v1
kind: Secret
metadata:
  name: app-secrets
type: Opaque
stringData:
  password: your-password
  api-key: your-api-key
```

## 验证部署

### 1. 健康检查

```bash
# 检查主应用
curl http://localhost:8000/health

# 检查Prometheus
curl http://localhost:9090/-/healthy

# 检查Grafana
curl http://localhost:3000/api/health
```

### 2. 功能测试

```bash
# 运行单元测试
pytest tests/ -v

# 运行端到端测试
python -m pytest tests/test_pipeline.py -v

# 测试监控指标
curl http://localhost:8000/metrics
```

### 3. 性能测试

```bash
# 运行性能测试
python tests/performance_test.py --file-count=1000

# 查看性能指标
curl http://localhost:9090/api/v1/query?query=pipeline_processing_time_seconds
```

### 4. 验证清单

- [ ] 应用正常启动
- [ ] Prometheus能够抓取指标
- [ ] Grafana面板正常显示
- [ ] 告警规则生效
- [ ] 日志正常收集
- [ ] 文件处理功能正常

## 维护更新

### 1. 日志管理

#### 日志轮转配置

```yaml
# /etc/logrotate.d/data-format-governance
/data-format-governance/logs/*.log {
    daily
    rotate 7
    compress
    delaycompress
    notifempty
    create 0640 root root
}
```

#### 清理旧日志

```bash
# 手动清理
find logs/ -name "*.log" -mtime +7 -delete

# 自动清理（crontab）
0 0 * * * find logs/ -name "*.log" -mtime +7 -delete
```

### 2. 数据备份

#### 配置文件备份

```bash
# 备份配置
tar -czf config-backup-$(date +%Y%m%d).tar.gz config/

# 恢复配置
tar -xzf config-backup-20240101.tar.gz
```

#### 定时备份

```bash
# crontab配置
0 2 * * * tar -czf /backup/config-$(date +\%Y\%m\%d).tar.gz /data-format-governance/config
```

### 3. 更新流程

#### 应用更新

```bash
# 拉取新代码
git pull origin main

# 更新依赖
pip install -r requirements.txt

# 运行测试
pytest tests/ -v

# 重启服务
docker-compose restart
```

#### 监控组件更新

```bash
# 更新Prometheus
docker-compose pull prometheus
docker-compose up -d prometheus

# 更新Grafana
docker-compose pull grafana
docker-compose up -d grafana
```

### 4. 灾难恢复

#### 数据恢复

```bash
# 恢复处理结果
cp -r /backup/output/* data/output/

# 恢复配置文件
tar -xzf /backup/config-backup.tar.gz
```

#### 服务恢复

```bash
# 停止所有服务
docker-compose down

# 清理数据卷（谨慎）
docker-compose down -v

# 重新启动
docker-compose up -d

# 验证服务
docker-compose ps
```

### 5. 监控维护

#### Prometheus维护

```bash
# 查看存储使用
du -sh data/prometheus/

# 清理旧数据
curl -X POST http://localhost:9090/api/v1/admin/tsdb/delete_series
```

#### Grafana维护

```bash
# 备份数据库
docker exec grafana grafana-cli admin reset-admin-password admin

# 清理旧面板
find data/grafana/dashboards -name "*.json" -mtime +30 -delete
```

### 6. 性能调优

#### JVM调优（如适用）

```bash
# 设置JVM参数
export JAVA_OPTS="-Xms4g -Xmx8g -XX:+UseG1GC"
```

#### Ray调优

```python
# 在代码中调整
ray.init(
    num_cpus=8,
    num_gpus=2,
    memory=16*1024*1024*1024,
    object_store_memory=4*1024*1024*1024
)
```

### 7. 安全更新

#### 依赖检查

```bash
# 检查已知漏洞
pip audit

# 更新有漏洞的包
pip install --upgrade package-name
```

#### 安全扫描

```bash
# 运行安全扫描
docker run --rm -v $(pwd):/src aquasec/trivy:latest /src
```

## 故障排查

### 常见问题

| 问题 | 可能原因 | 解决方案 |
|------|---------|---------|
| 应用启动失败 | 端口被占用 | 检查端口占用，杀掉进程 |
| Prometheus无法抓取 | 网络不通 | 检查防火墙和网络配置 |
| Grafana无数据 | 数据源配置错误 | 检查Prometheus连接 |
| 处理速度慢 | 资源不足 | 增加Worker数量 |
| 内存溢出 | 文件过大 | 分批处理，调整参数 |

### 日志位置

| 组件 | 日志位置 |
|------|---------|
| 主应用 | logs/app.log |
| Prometheus | docker logs prometheus |
| Grafana | docker logs grafana |
| Ray | /tmp/ray/session_latest/logs |