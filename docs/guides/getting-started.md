# 快速开始指南

本指南将帮助您在最短时间内上手数据格式治理系统。

## 1. 环境准备

### 1.1 系统要求

- 操作系统：Windows/Linux/macOS
- Python版本：3.7或更高
- 内存：最低8GB，推荐16GB
- 磁盘空间：至少10GB可用空间

### 1.2 安装Python依赖

打开终端并执行以下命令安装所有依赖：

```bash
pip install paddlepaddle opencv-python pypdf2 lxml spacy nltk jsonschema ray pandas numpy pytest prometheus_client psutil
```

### 1.3 下载NLP模型（可选）

如果需要使用spaCy的NLP功能，需要下载对应的语言模型：

```bash
python -m spacy download zh_core_web_sm
```

## 2. 基本使用

### 2.1 处理单个文件

使用系统处理单个文本文件：

```bash
python pipeline.py data/input/sample.txt data/output/
```

处理完成后，输出文件将保存在 `data/output/sample.json`。

### 2.2 处理目录

批量处理目录中的所有文件：

```bash
python pipeline.py data/input/ data/output/
```

### 2.3 输出格式

处理后的数据采用Alpaca格式：

```json
{
  "instruction": "处理文本的指令",
  "input": "输入内容",
  "output": "处理后的输出内容"
}
```

## 3. 配置调整

### 3.1 修改输入输出路径

编辑 `pipeline.py` 文件中的 `run` 方法：

```python
if __name__ == "__main__":
    pipeline = DataFormatGovernancePipeline()
    pipeline.run('your/input/path', 'your/output/path')
```

### 3.2 调整处理参数

在 `pipeline.py` 中可以调整以下参数：

- **OCR引擎**：切换PaddleOCR/EasyOCR
- **Schema格式**：修改 `convert_to_format` 方法
- **质量检测阈值**：编辑 `quality_checker.py`

## 4. 监控系统

### 4.1 启动监控组件

使用Docker Compose启动监控堆栈：

```bash
docker-compose up -d
```

### 4.2 访问监控界面

启动后可以通过以下地址访问：

| 服务 | 地址 | 默认账号 |
|------|------|---------|
| Prometheus | http://localhost:9090 | - |
| Grafana | http://localhost:3000 | admin/admin |
| Kibana | http://localhost:5601 | - |

### 4.3 查看指标

访问 Prometheus 地址，使用以下查询查看指标：

```
# 查看CPU使用率
system_cpu_usage

# 查看处理的文件数
pipeline_processed_files_total

# 查看处理错误数
pipeline_processing_errors_total
```

## 5. 日志管理

### 5.1 查看应用日志

日志文件位于 `logs/app.log`：

```bash
tail -f logs/app.log
```

### 5.2 配置日志级别

编辑 `monitoring/elk/log_config.py` 修改日志级别：

```python
logging.basicConfig(
    level=logging.INFO,  # 改为DEBUG获取更详细日志
    ...
)
```

## 6. 常见问题

### 6.1 OCR模型下载失败

如果网络问题导致OCR模型下载失败，可以手动下载或使用离线模式：

```python
# 在ocr_processor.py中设置
self.ocr = PaddleOCR(use_angle_cls=True, lang='ch', use_gpu=False)
```

### 6.2 内存不足

处理大文件时如果内存不足，可以：

1. 减小批量处理大小
2. 启用流式处理模式
3. 增加系统内存

### 6.3 Ray集群连接失败

确保Ray服务正常启动：

```bash
ray start --head
```

## 7. 下一步

- 阅读 [使用指南](user-guide.md) 了解更多高级功能
- 参考 [API文档](../api/reference.md) 进行开发
- 查看 [架构设计文档](../guides/architecture.md) 了解系统设计