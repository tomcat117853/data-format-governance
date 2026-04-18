# API参考文档

本文档详细介绍数据格式治理系统中各个模块的API接口。

## 1. 格式解析层

### 1.1 OCR处理器 (OCRProcessor)

OCR处理器用于从图像中提取文本。

#### 初始化

```python
from format_parser.ocr_processor import OCRProcessor

processor = OCRProcessor()
```

#### 方法

**process_image(image_path)**

从图像文件中提取文本。

| 参数 | 类型 | 说明 |
|------|------|------|
| image_path | str | 图像文件路径 |

**返回值：** str - 提取的文本内容

**示例：**

```python
text = processor.process_image('path/to/image.jpg')
print(text)
```

**process_frame(frame)**

从图像帧中提取文本（用于视频处理）。

| 参数 | 类型 | 说明 |
|------|------|------|
| frame | numpy.ndarray | 图像帧数据 |

**返回值：** str - 提取的文本内容

### 1.2 PDF处理器 (PDFProcessor)

PDF处理器用于从PDF文件中提取文本和元数据。

#### 初始化

```python
from format_parser.pdf_processor import PDFProcessor

processor = PDFProcessor()
```

#### 方法

**process_pdf(pdf_path)**

从PDF文件中提取所有文本。

| 参数 | 类型 | 说明 |
|------|------|------|
| pdf_path | str | PDF文件路径 |

**返回值：** str - 提取的文本内容

**示例：**

```python
text = processor.process_pdf('path/to/document.pdf')
print(text)
```

**get_metadata(pdf_path)**

获取PDF文件的元数据信息。

| 参数 | 类型 | 说明 |
|------|------|------|
| pdf_path | str | PDF文件路径 |

**返回值：** dict - 元数据字典

**示例：**

```python
metadata = processor.get_metadata('path/to/document.pdf')
print(metadata)
```

## 2. 语义清洗层

### 2.1 文本处理器 (TextProcessor)

文本处理器用于清洗和重组文本内容。

#### 初始化

```python
from semantic_cleaner.text_processor import TextProcessor

processor = TextProcessor()
```

#### 方法

**clean_text(text)**

清洗文本中的多余空格和换行符。

| 参数 | 类型 | 说明 |
|------|------|------|
| text | str | 原始文本 |

**返回值：** str - 清洗后的文本

**示例：**

```python
cleaned = processor.clean_text("  Hello   World  \n\n  ")
# 结果: "Hello World\nTest"
```

**reorganize_paragraphs(text)**

重组文本段落，将短句合并成段落。

| 参数 | 类型 | 说明 |
|------|------|------|
| text | str | 原始文本 |

**返回值：** str - 重组后的文本

**示例：**

```python
reorganized = processor.reorganize_paragraphs(text)
```

**identify_code_blocks(text)**

识别文本中的代码块。

| 参数 | 类型 | 说明 |
|------|------|------|
| text | str | 原始文本 |

**返回值：** list - 代码块列表

**示例：**

```python
code_blocks = processor.identify_code_blocks(text)
for block in code_blocks:
    print(block)
```

**restore_tables(text)**

还原文本中的表格结构。

| 参数 | 类型 | 说明 |
|------|------|------|
| text | str | 原始文本 |

**返回值：** list - 表格列表

**示例：**

```python
tables = processor.restore_tables(text)
for table in tables:
    print(table)
```

## 3. 标准化转换层

### 3.1 Schema验证器 (SchemaValidator)

Schema验证器用于验证和转换数据格式。

#### 初始化

```python
from standardizer.schema_validator import SchemaValidator

validator = SchemaValidator()
```

#### 支持的格式

- `alpaca` - Alpaca格式
- `sharegpt` - ShareGPT格式

#### 方法

**validate(data, format_type)**

验证数据是否符合指定格式的Schema。

| 参数 | 类型 | 说明 |
|------|------|------|
| data | dict | 待验证的数据 |
| format_type | str | 格式类型 ('alpaca' 或 'sharegpt') |

**返回值：** bool - 验证是否通过，如果失败返回(False, error_message)

**示例：**

```python
data = {
    'instruction': 'Test instruction',
    'input': 'Test input',
    'output': 'Test output'
}
is_valid = validator.validate(data, 'alpaca')
```

**convert_to_format(data, format_type)**

将数据转换为指定格式。

| 参数 | 类型 | 说明 |
|------|------|------|
| data | dict | 原始数据 |
| format_type | str | 目标格式 |

**返回值：** dict - 转换后的数据

**示例：**

```python
converted = validator.convert_to_format(data, 'alpaca')
```

### 3.2 质量检测器 (QualityChecker)

质量检测器用于检测数据质量问题。

#### 初始化

```python
from standardizer.quality_checker import QualityChecker

checker = QualityChecker()
```

#### 方法

**detect_pii(text)**

检测文本中的个人身份信息(PII)。

| 参数 | 类型 | 说明 |
|------|------|------|
| text | str | 待检测的文本 |

**返回值：** dict - 检测到的PII类型和内容

**支持的PII类型：**
- `email` - 邮箱地址
- `phone` - 电话号码
- `id_card` - 身份证号

**示例：**

```python
pii = checker.detect_pii("我的邮箱是test@example.com")
# 结果: {'email': ['test@example.com']}
```

**check_toxicity(text)**

检查文本的毒性分数。

| 参数 | 类型 | 说明 |
|------|------|------|
| text | str | 待检测的文本 |

**返回值：** int - 毒性分数（越高越有毒）

**示例：**

```python
score = checker.check_toxicity("这是一个正常文本")
# 结果: 0
```

**analyze_length_distribution(texts)**

分析文本集合的长度分布。

| 参数 | 类型 | 说明 |
|------|------|------|
| texts | list | 文本列表 |

**返回值：** dict - 长度分布统计

**示例：**

```python
stats = checker.analyze_length_distribution(["短", "中等长度", "很长的文本"])
# 结果: {'mean': 10.0, 'median': 10.0, 'min': 1, 'max': 20, 'std': 8.0}
```

**filter_low_quality(data, min_length=50, max_length=10000, max_toxicity=0)**

过滤低质量数据。

| 参数 | 类型 | 说明 |
|------|------|------|
| data | list | 数据列表 |
| min_length | int | 最小长度阈值 |
| max_length | int | 最大长度阈值 |
| max_toxicity | int | 最大毒性分数 |

**返回值：** list - 过滤后的数据

**示例：**

```python
filtered = checker.filter_low_quality(data_list, min_length=100, max_toxicity=2)
```

## 4. 分布式处理层

### 4.1 Ray处理器 (RayProcessor)

Ray处理器用于分布式并行处理数据。

#### 初始化

```python
from distributed_processor.ray_processor import RayProcessor

processor = RayProcessor(num_workers=4)
```

| 参数 | 类型 | 说明 |
|------|------|------|
| num_workers | int | Worker数量，默认为4 |

#### 方法

**process_batch(files)**

批量处理文件列表。

| 参数 | 类型 | 说明 |
|------|------|------|
| files | list | 文件路径列表 |

**返回值：** list - 处理结果列表

**示例：**

```python
results = processor.process_batch(['file1.txt', 'file2.txt'])
```

**process_directory(input_dir, output_dir)**

处理整个目录中的文件。

| 参数 | 类型 | 说明 |
|------|------|------|
| input_dir | str | 输入目录路径 |
| output_dir | str | 输出目录路径 |

**示例：**

```python
processor.process_directory('data/input/', 'data/output/')
```

**shutdown()**

关闭Ray处理器。

**示例：**

```python
processor.shutdown()
```

## 5. 主流水线

### 5.1 数据格式治理流水线 (DataFormatGovernancePipeline)

整合所有模块的端到端处理流水线。

#### 初始化

```python
from pipeline import DataFormatGovernancePipeline

pipeline = DataFormatGovernancePipeline()
```

#### 方法

**process_file(file_path)**

处理单个文件。

| 参数 | 类型 | 说明 |
|------|------|------|
| file_path | str | 文件路径 |

**返回值：** dict - 处理结果

**示例：**

```python
result = pipeline.process_file('path/to/file.txt')
```

**process_directory(input_dir, output_dir)**

处理目录中的所有文件。

| 参数 | 类型 | 说明 |
|------|------|------|
| input_dir | str | 输入目录路径 |
| output_dir | str | 输出目录路径 |

**示例：**

```python
pipeline.process_directory('data/input/', 'data/output/')
```

**distributed_process(input_dir, output_dir)**

使用Ray分布式处理目录中的所有文件。

| 参数 | 类型 | 说明 |
|------|------|------|
| input_dir | str | 输入目录路径 |
| output_dir | str | 输出目录路径 |

**示例：**

```python
pipeline.distributed_process('data/input/', 'data/output/')
```

**run(input_path, output_path)**

运行流水线，支持文件和目录处理。

| 参数 | 类型 | 说明 |
|------|------|------|
| input_path | str | 输入文件或目录路径 |
| output_path | str | 输出文件或目录路径 |

**示例：**

```python
pipeline.run('data/input/', 'data/output/')
```

## 6. 监控模块

### 6.1 指标暴露器

启动指标HTTP服务器，暴露系统和应用指标。

```bash
python monitoring/scripts/metrics_exporter.py
```

暴露的指标：
- `system_cpu_usage` - 系统CPU使用率
- `system_memory_usage` - 系统内存使用率
- `system_disk_usage` - 系统磁盘使用率
- `pipeline_processing_time_seconds` - 流水线处理时间
- `pipeline_processing_errors_total` - 处理错误总数
- `pipeline_processed_files_total` - 已处理文件总数

### 6.2 日志收集器

启动日志收集服务。

```bash
python monitoring/scripts/log_collector.py
```

### 6.3 告警发送器

发送告警通知。

```python
from monitoring.scripts.alert_sender import AlertSender

sender = AlertSender()
sender.send_alert('critical', '错误标题', '错误描述')
```

## 7. 配置常量

### 7.1 Schema格式

**Alpaca格式：**

```json
{
  "instruction": "指令文本",
  "input": "输入文本",
  "output": "输出文本"
}
```

**ShareGPT格式：**

```json
{
  "conversations": [
    {"from": "human", "value": "用户消息"},
    {"from": "gpt", "value": "助手回复"}
  ]
}
```

### 7.2 PII检测模式

| 类型 | 正则表达式 |
|------|-----------|
| email | `[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}` |
| phone | `1[3-9]\d{9}` |
| id_card | `[1-9]\d{5}(18\|19\|20)\d{2}(0[1-9]\|1[0-2])(0[1-9]\|[12]\d\|3[01])\d{3}[0-9Xx]` |