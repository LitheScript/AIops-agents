# RCA诊断服务使用指南

## 📋 概述

RCA诊断服务 (`rca_diagnosis_service.py`) 提供了完整的根因分析流程，能够自动生成详细的根因分析文档。

## 🔍 诊断流程

### 6步诊断流程

```
1. 指标选择
   └─> 使用LLM从177个指标中选择10个最相关的指标

2. 数据收集
   └─> 查询选中指标的时间序列数据（最近1小时）

3. 异常检测
   └─> 使用MAD算法检测指标中的异常点

4. 根因分析
   └─> 使用LLM综合分析，确定最可能的根因

5. 生成建议
   └─> 基于根因生成具体的行动建议

6. 生成报告
   └─> 生成结构化的RCA报告（JSON + Markdown）
```

## 🚀 使用方法

### 基本使用

```python
from rca_diagnosis_service import generate_rca_report, format_report_markdown
from mcp_tools.config import Settings

# 配置
settings = Settings(
    prometheus_endpoint="http://192.168.199.5:31091",
    siliconflow_api_key="sk-xxx",
    siliconflow_model="Qwen/Qwen2.5-72B-Instruct",
)

# 生成报告
incident = "API服务响应时间从平均100ms突然飙升到2秒，同时错误率从0.1%增加到5%"
report = generate_rca_report(incident, "INC-2024-001", settings)

# 格式化为Markdown
markdown = format_report_markdown(report)
print(markdown)

# 保存报告
with open("rca_report.md", "w", encoding="utf-8") as f:
    f.write(markdown)
```

### 命令行使用

```bash
python rca_diagnosis_service.py
```

## 📊 报告内容

生成的RCA报告包含以下部分：

### 1. 基本信息
- 事件ID
- 状态（completed/in_progress/failed）
- 生成时间
- 置信度评分

### 2. 执行摘要
- 200-300字的详细事件摘要
- 说明发生了什么、为什么发生、影响范围

### 3. 主要根因
- **单一、明确的根因描述**
- 置信度评分（0.0-1.0）

### 4. 事件时间线
- 诊断过程中的关键事件
- 格式：`HH:MM:SS - 事件描述`

### 5. 支持证据
每个证据包含：
- **类型**: metric/log/config/topology
- **描述**: 自然语言总结
- **查询/来源**: PromQL查询或数据来源
- **数据片段**: 原始数据片段

### 6. 促成因素
- 其他促成因素（非主要根因）

### 7. 参考知识
- 使用的SOPs、Runbooks或历史事件

### 8. 建议行动
- 按优先级排序的行动建议
- 包括缓解措施和预防措施

### 9. 诊断轨迹
- 完整的诊断过程记录
- 用于调试和审计

## 📝 报告示例

### JSON格式
```json
{
  "incident_id": "INC-2024-001",
  "status": "completed",
  "primary_root_cause": "内存使用激增导致的API服务性能下降",
  "confidence_score": 0.85,
  "summary": "详细的事件摘要...",
  "timeline_of_events": [
    "10:01:23 - 选择了 10 个关键指标",
    "10:01:45 - 在 prometheus_http_requests_total 上检测到 2 个异常点"
  ],
  "supporting_evidence": [
    {
      "type": "metric",
      "description": "prometheus_http_requests_total的时间序列数据",
      "query_or_source": "rate(prometheus_http_requests_total[5m])",
      "data_snippet": "最新值: {...}, 数据点数量: 21"
    }
  ],
  "recommended_actions": [
    "检查内存使用情况，排查内存泄漏",
    "考虑增加内存限制或优化内存使用"
  ]
}
```

### Markdown格式
```markdown
# 根因分析报告 (RCA Report)

## 基本信息
- **事件ID**: INC-2024-001
- **状态**: completed
- **置信度**: 85.00%

## 执行摘要
[详细摘要...]

## 主要根因
**内存使用激增导致的API服务性能下降**

## 事件时间线
- 10:01:23 - 选择了 10 个关键指标
- 10:01:45 - 检测到异常

## 支持证据
[证据列表...]

## 建议行动
1. 检查内存使用情况
2. 考虑扩容
...
```

## 🔧 高级用法

### 自定义诊断流程

```python
from rca_diagnosis_service import RCADiagnosisService

service = RCADiagnosisService(settings)

# 执行诊断
report = service.diagnose(
    incident_description="服务延迟飙升",
    incident_id="INC-CUSTOM-001"
)

# 访问诊断轨迹
trajectory = report.agent_trajectory
for step in trajectory:
    print(f"{step['step']}: {step['timestamp']}")
```

### 集成到智能体

```python
from agents.part6_structured_output.report import save_report_to_knowledge_base

# 生成报告
report = generate_rca_report(incident, incident_id, settings)

# 保存到知识库（用于未来学习）
save_report_to_knowledge_base(report, settings.knowledge_base_path)
```

## 📈 诊断质量

### 置信度评分说明

- **0.9-1.0**: 高置信度，根因明确，证据充分
- **0.7-0.9**: 中等置信度，根因较明确，但可能需要进一步验证
- **0.5-0.7**: 低置信度，根因不确定，需要人工审查
- **< 0.5**: 无法确定根因，需要更多信息

### 提高诊断质量的方法

1. **提供详细的事件描述**
   - 包含时间、服务名称、具体症状
   - 例如："payment服务在10:00-10:15期间P99延迟从100ms飙升到2秒"

2. **确保Prometheus数据可用**
   - 检查Prometheus连接
   - 确保相关指标有数据

3. **使用合适的LLM模型**
   - 复杂场景使用更强的模型（如Qwen3-Next-80B）
   - 简单场景使用标准模型即可

## 🎯 最佳实践

1. **事件描述要具体**
   - ✅ "payment服务P99延迟从100ms飙升到2秒，错误率从0.1%增加到5%"
   - ❌ "服务慢了"

2. **及时诊断**
   - 在事件发生后尽快诊断
   - 数据越新鲜，诊断越准确

3. **保存报告**
   - 所有报告都应保存
   - 用于知识库学习和历史参考

4. **人工审查**
   - 对于低置信度报告，需要人工审查
   - 结合SRE经验进行验证

## 🔗 相关文档

- `TEST_REPORT.md`: 测试报告
- `TECH_ROADMAP.md`: 技术路线
- `ARCHITECTURE.md`: 架构设计
- `MODELSCOPE_INTEGRATION.md`: ModelScope集成指南

