# 使用指南

本文档提供数据格式治理系统的详细使用说明和最佳实践。

## 目录

1. [基本概念](#基本概念)
2. [完整工作流程](#完整工作流程)
3. [配置管理](#配置管理)
4. [高级功能](#高级功能)
5. [性能优化](#性能优化)
6. [最佳实践](#最佳实践)
7. [故障排除](#故障排除)

## 基本概念

### 流水线阶段

数据格式治理系统由四个主要阶段组成：

1. **格式解析层**：将各种格式的文件转换为文本
2. **语义清洗层**：清洗和重组文本内容
3. **标准化转换层**：验证和转换数据格式
4. **分布式处理层**：并行处理大规模数据

### 数据格式

系统支持多种训练数据格式：

- **Alpaca格式**：适用于单轮对话
- **ShareGPT格式**：适用于多轮对话

## 完整工作流程

### 步骤1：准备输入数据

将待处理的文件放入输入目录：

```
data/
└── input/
    ├── document1.txt
    ├── document2.pdf
    └── image1.jpg
```

### 步骤2：配置处理参数

根据需要调整 `pipeline.py` 中的配置：

```python
# 选择OCR引擎
self.ocr_processor = OCRProcessor()  # 或 EasyOCRProcessor()

# 配置Schema格式
format_type = 'alpaca'  # 或 'sharegpt'

# 配置质量检测阈值
min_length = 50
max_length = 10000
max_toxicity = 0
```

### 步骤3：运行流水线

处理单个文件：

```python
pipeline = DataFormatGovernancePipeline()
result = pipeline.process_file('data/input/sample.txt')
```

处理目录：

```python
pipeline.process_directory('data/input/', 'data/output/')
```

### 步骤4：查看输出结果

输出文件位于指定的输出目录：

```
data/
└── output/
    ├── sample.json
    ├── document1.json
    └── ...
```

## 配置管理

### OCR配置

编辑 `format_parser/ocr_processor.py`：

```python
class OCRProcessor:
    def __init__(self):
        # 配置OCR参数
        self.ocr = PaddleOCR(
            use_angle_cls=True,
            lang='ch',  # 中文
            use_gpu=False  # 是否使用GPU
        )
```

### Schema验证配置

编辑 `standardizer/schema_validator.py`：

```python
class SchemaValidator:
    def __init__(self):
        self.schemas = {
            'alpaca': {
                'type': 'object',
                'properties': {
                    'instruction': {'type': 'string'},
                    'input': {'type': 'string'},
                    'output': {'type': 'string'}
                },
                'required': ['instruction', 'output']
            }
        }
```

### 质量检测配置

编辑 `standardizer/quality_checker.py`：

```python
class QualityChecker:
    def __init__(self):
        # 配置PII检测模式
        self.pii_patterns = {
            'email': r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}',
            'phone': r'1[3-9]\d{9}',
            # 添加自定义模式
            'custom': r'your-pattern-here'
        }
```

### 分布式处理配置

编辑 `distributed_processor/ray_processor.py`：

```python
class RayProcessor:
    def __init__(self, num_workers: int = 4):
        # 调整Worker数量
        self.num_workers = num_workers
        ray.init(ignore_reinit_error=True)
```

## 高级功能

### 1. 自定义处理流水线

创建自定义的流水线来处理特定类型的数据：

```python
from format_parser.pdf_processor import PDFProcessor
from semantic_cleaner.text_processor import TextProcessor
from standardizer.schema_validator import SchemaValidator
from standardizer.quality_checker import QualityChecker

class CustomPipeline:
    def __init__(self):
        self.pdf_processor = PDFProcessor()
        self.text_processor = TextProcessor()
        self.schema_validator = SchemaValidator()
        self.quality_checker = QualityChecker()

    def process(self, file_path):
        # 自定义处理逻辑
        text = self.pdf_processor.process_pdf(file_path)
        cleaned = self.text_processor.clean_text(text)
        # ... 更多处理步骤
        return result
```

### 2. 批量处理

处理大量文件时使用批量处理：

```python
from distributed_processor.ray_processor import RayProcessor

processor = RayProcessor(num_workers=8)
results = processor.process_batch(file_list)
processor.shutdown()
```

### 3. 质量过滤

使用质量检测器过滤低质量数据：

```python
checker = QualityChecker()

# 检测PII
pii = checker.detect_pii(text)
if pii:
    print(f"警告：检测到PII信息: {pii}")

# 检查毒性
toxicity = checker.check_toxicity(text)
if toxicity > 0:
    print(f"警告：检测到毒性内容，分数: {toxicity}")

# 长度分析
stats = checker.analyze_length_distribution(texts)
print(f"平均长度: {stats['mean']}")
```

### 4. 格式转换

在不同的数据格式之间转换：

```python
validator = SchemaValidator()

# Alpaca转ShareGPT
alpaca_data = {
    'instruction': '问题',
    'input': '上下文',
    'output': '回答'
}

sharegpt_data = validator.convert_to_format(alpaca_data, 'sharegpt')
```

## 性能优化

### 1. 调整Worker数量

根据CPU核心数调整Worker数量：

```python
# 获取CPU核心数
import os
cpu_count = os.cpu_count()

# 设置Worker数量为CPU核心数的75%
processor = RayProcessor(num_workers=int(cpu_count * 0.75))
```

### 2. 启用GPU加速

对于OCR处理，启用GPU可以显著提升性能：

```python
# 在ocr_processor.py中
self.ocr = PaddleOCR(use_gpu=True)
```

### 3. 批量大小调整

根据可用内存调整批量大小：

```python
# 小内存环境
batch_size = 10

# 大内存环境
batch_size = 100
```

### 4. 缓存机制

对于重复处理相同文件的情况，使用缓存：

```python
import hashlib

def get_file_hash(file_path):
    with open(file_path, 'rb') as f:
        return hashlib.md5(f.read()).hexdigest()

cached_results = {}

def process_with_cache(file_path):
    file_hash = get_file_hash(file_path)
    if file_hash in cached_results:
        return cached_results[file_hash]
    result = process_file(file_path)
    cached_results[file_hash] = result
    return result
```

## 最佳实践

### 1. 数据准备

- 确保输入文件编码为UTF-8
- 避免处理过大的单个文件（建议小于100MB）
- 使用清晰的文件命名规范

### 2. 配置优化

- 生产环境禁用调试日志
- 合理设置质量检测阈值
- 定期备份配置文件

### 3. 监控维护

- 定期检查监控指标
- 设置合理的告警阈值
- 保持日志文件定期归档

### 4. 错误处理

```python
try:
    result = pipeline.process_file(file_path)
except FileNotFoundError:
    print(f"文件不存在: {file_path}")
except PermissionError:
    print(f"权限不足: {file_path}")
except Exception as e:
    print(f"处理失败: {str(e)}")
```

### 5. 安全考虑

- 定期扫描敏感信息泄露
- 使用安全的日志级别
- 限制PII信息的保留时间

## 故障排除

### 问题1：OCR识别率低

**可能原因：**
- 图像质量差
- 语言设置不正确
- 缺少必要的字体

**解决方案：**
1. 预处理图像（去噪、增强对比度）
2. 检查OCR语言设置
3. 安装必要的字体包

### 问题2：处理速度慢

**可能原因：**
- Worker数量不足
- 内存不足
- 磁盘I/O瓶颈

**解决方案：**
1. 增加Worker数量
2. 使用更高配置的机器
3. 使用SSD存储

### 问题3：内存溢出

**可能原因：**
- 单个文件过大
- 同时处理文件过多
- 内存泄漏

**解决方案：**
1. 分批处理大文件
2. 减少Worker数量
3. 检查并修复内存泄漏

### 问题4：Schema验证失败

**可能原因：**
- 数据格式不匹配
- 缺少必需字段
- 字段类型错误

**解决方案：**
1. 检查数据格式
2. 补全必需字段
3. 转换字段类型

### 问题5：Ray集群连接失败

**可能原因：**
- Ray服务未启动
- 端口被占用
- 网络配置错误

**解决方案：**
1. 启动Ray服务：`ray start --head`
2. 检查端口占用：`netstat -an | grep 6379`
3. 检查防火墙设置

## 监控和维护

### 日常检查清单

- [ ] 检查Prometheus指标是否正常
- [ ] 查看Grafana面板是否有异常
- [ ] 检查日志文件大小
- [ ] 验证告警规则是否生效
- [ ] 备份重要配置文件

### 定期维护任务

| 任务 | 频率 |
|------|------|
| 清理过期日志 | 每周 |
| 重启监控组件 | 每月 |
| 更新依赖包 | 季度 |
| 备份配置文件 | 每月 |
| 性能调优评估 | 季度 |

### 紧急响应流程

1. 收到告警后立即查看详情
2. 确定问题影响范围
3. 采取临时措施（如重启服务）
4. 分析根本原因
5. 实施永久解决方案
6. 验证问题已解决
7. 更新文档和知识库