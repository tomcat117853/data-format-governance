# 用户场景测试指南

本文档帮助您进行数据格式治理系统的实际用户场景测试。

## 测试准备

### 1. 检查系统状态

首先确认系统各组件运行正常：

```powershell
# 检查正在运行的监控组件
Get-Process python | Select-Object Id, ProcessName, CPU

# 检查端口占用
netstat -ano | Select-String "8000|9090|3000|5601"
```

### 2. 已创建的测试数据

测试数据位于 `data/test/` 目录：

| 文件 | 说明 | 场景 |
|------|------|------|
| test_conversation.txt | 对话和问答数据 | 基本功能测试 |
| test_complex.txt | 代码、表格、PII混合数据 | 复杂场景测试 |
| test_multilang.txt | 中英文混合内容 | 多语言测试 |
| sample.txt | 简单文本 | 快速验证 |

### 3. 预期输出位置

测试输出将保存到 `data/output/` 目录。

## 测试场景

### 场景1：基本对话数据处理

**目标：** 验证系统对标准对话数据的处理能力

**测试步骤：**

1. 准备数据：将 `test_conversation.txt` 复制到输入目录
2. 运行处理：
```powershell
python pipeline.py data/test/test_conversation.txt data/output/
```
3. 查看结果：
```powershell
Get-Content data/output/test_conversation.json
```

**预期结果：**
- 生成JSON格式的Alpaca数据
- 包含instruction、input、output字段
- 对话内容正确转换

**验证要点：**
- [ ] 文件成功处理，无错误
- [ ] 输出格式符合Alpaca Schema
- [ ] 对话内容完整保留

---

### 场景2：代码和表格识别

**目标：** 验证系统对代码块和表格的识别能力

**测试步骤：**

1. 运行处理：
```powershell
python pipeline.py data/test/test_complex.txt data/output/
```
2. 查看结果：
```powershell
Get-Content data/output/test_complex.json
```

**预期结果：**
- 代码块用```标记保留
- 表格结构完整
- 代码语法正确

**验证要点：**
- [ ] Python代码块被正确识别
- [ ] JavaScript代码块被正确识别
- [ ] 表格结构被还原
- [ ] 代码内容未被破坏

---

### 场景3：PII信息检测

**目标：** 验证PII检测功能是否正常工作

**测试步骤：**

1. 运行处理：
```powershell
python pipeline.py data/test/test_complex.txt data/output/
```
2. 检查控制台输出

**预期结果：**
系统应输出类似以下信息：
```
PII detected in data/test/test_complex.txt: {'phone': ['13812345678', '13987654321'], 'email': ['chenxiaoming@email.com', 'liudehua@example.com']}
```

**验证要点：**
- [ ] 电话号码被检测到
- [ ] 邮箱地址被检测到
- [ ] 控制台正确输出告警信息

---

### 场景4：多语言文本处理

**目标：** 验证系统对中英文混合内容的处理能力

**测试步骤：**

1. 运行处理：
```powershell
python pipeline.py data/test/test_multilang.txt data/output/
```
2. 查看结果：
```powershell
Get-Content data/output/test_multilang.json
```

**预期结果：**
- 中英文内容都能正确处理
- 段落结构正确
- 技术术语完整保留

**验证要点：**
- [ ] 中文内容正确处理
- [ ] 英文内容正确处理
- [ ] 中英文混合段落正确处理

---

### 场景5：批量目录处理

**目标：** 验证系统的批量处理能力

**测试步骤：**

1. 创建一个包含多个文件的目录：
```powershell
Copy-Item data/test/*.txt data/input/
```
2. 运行批量处理：
```powershell
python pipeline.py data/input/ data/output/
```
3. 查看输出文件：
```powershell
Get-ChildItem data/output/
```

**预期结果：**
- 所有文件都被处理
- 每个输入文件对应一个JSON输出文件
- 处理过程无遗漏

**验证要点：**
- [ ] 所有文件都被处理
- [ ] 输出文件数量与输入文件数量一致
- [ ] 无文件被遗漏或重复处理

---

### 场景6：监控系统验证

**目标：** 验证监控系统各组件正常工作

**测试步骤：**

1. 检查指标暴露（另一个终端）：
```powershell
# 在终端3中运行
python monitoring/scripts/metrics_exporter.py

# 在浏览器或curl中访问
curl http://localhost:8000/metrics
```

2. 检查日志收集（另一个终端）：
```powershell
# 在终端4中运行
python monitoring/scripts/log_collector.py

# 检查处理后的日志
Get-Content logs/processed/*.json | Select-Object -First 1
```

**预期结果：**
- 指标端点返回Prometheus格式指标
- 日志被正确收集和处理
- 系统指标正常上报

**验证要点：**
- [ ] 指标端点可访问
- [ ] system_cpu_usage指标存在
- [ ] pipeline_processed_files_total指标存在
- [ ] 日志收集正常

---

### 场景7：分布式处理

**目标：** 验证Ray分布式处理功能

**测试步骤：**

1. 确保Ray正常运行：
```powershell
ray status
```

2. 运行分布式处理：
```powershell
python -c "
from pipeline import DataFormatGovernancePipeline
pipeline = DataFormatGovernancePipeline()
pipeline.distributed_process('data/test/', 'data/output/distributed/')
"
```

3. 检查输出：
```powershell
Get-ChildItem data/output/distributed/
```

**预期结果：**
- 使用Ray进行并行处理
- 处理速度比单机更快
- 所有文件都被正确处理

**验证要点：**
- [ ] Ray集群正常连接
- [ ] 任务被分配到多个worker
- [ ] 处理结果正确

---

## 测试结果记录表

| 测试场景 | 状态 | 通过 | 失败 | 备注 |
|---------|------|------|------|------|
| 基本对话处理 | 待测试 | □ | □ | |
| 代码表格识别 | 待测试 | □ | □ | |
| PII信息检测 | 待测试 | □ | □ | |
| 多语言处理 | 待测试 | □ | □ | |
| 批量目录处理 | 待测试 | □ | □ | |
| 监控系统验证 | 待测试 | □ | □ | |
| 分布式处理 | 待测试 | □ | □ | |

## 常见问题排查

### 问题1：处理失败

**症状：** 运行pipeline.py时报错

**排查步骤：**
```powershell
# 检查Python环境
python --version

# 检查依赖包
pip list | Select-String "paddle|ray|spacy"

# 查看详细错误信息
python pipeline.py data/test/sample.txt data/output/ 2>&1
```

### 问题2：输出为空

**症状：** 处理成功但输出文件为空

**排查步骤：**
```powershell
# 检查输入文件
Get-Content data/test/sample.txt

# 检查输出目录权限
Get-Acl data/output/
```

### 问题3：PII检测不工作

**症状：** 包含PII的文本未被检测到

**排查步骤：**
```powershell
# 直接测试质量检测器
python -c "
from standardizer.quality_checker import QualityChecker
checker = QualityChecker()
result = checker.detect_pii('我的邮箱是test@email.com')
print(result)
"
```

### 问题4：监控指标不更新

**症状：** Prometheus无法抓取指标

**排查步骤：**
```powershell
# 检查指标端点
curl http://localhost:8000/metrics

# 检查Prometheus配置
Get-Content monitoring/prometheus/prometheus.yml
```

## 测试后清理

测试完成后，可以清理测试数据：

```powershell
# 清理测试输出
Remove-Item data/output/* -Force

# 清理监控日志
Remove-Item logs/processed/* -Force
Remove-Item logs/app.log -Force

# 重置测试数据
Copy-Item data/test/*.txt data/input/
```

## 测试报告模板

完成测试后，请填写以下报告：

```
测试日期：____年____月____日
测试人员：____________

1. 测试环境信息
   - Python版本：__________
   - 操作系统：__________
   - 硬件配置：__________

2. 测试执行情况
   - 总测试场景数：____
   - 通过场景数：____
   - 失败场景数：____

3. 发现的问题
   - 问题1：__________
   - 问题2：__________

4. 改进建议
   - 建议1：__________
   - 建议2：__________

5. 总体评价
   - 优缺点分析：__________
   - 是否可以上线：□ 是 □ 否
```