# AIOps RCA Agents

从数据收集到自主诊断：构建生产就绪的AIOps根因定位（RCA）智能体框架

## 项目结构

```
AIOps_agents/
├── mcp_tools/              # MCP工具库（Prometheus查询等）
│   ├── config.py           # 配置管理
│   ├── schemas.py          # Pydantic数据模型
│   ├── tools.py            # 核心工具函数
│   ├── time_parser.py      # 时间解析工具
│   └── rate_limiter.py     # 速率限制器
├── agents/                 # 智能体实现
│   ├── part1_basic_react/  # 第1部分：基础ReAct智能体
│   ├── part2_robust_tools/ # 第2部分：健壮工具设计
│   ├── part3_rag/          # 第3部分：RAG知识库
│   ├── part4_advanced_reasoning/  # 第4部分：高级推理
│   ├── part5_multi_agent/  # 第5部分：多智能体架构
│   └── part6_structured_output/   # 第6部分：结构化输出
├── examples/               # 使用示例
└── requirements.txt        # 依赖包
```

## 快速开始

### 1. 安装依赖

**使用UV（推荐，更快）**:
```bash
# 创建并激活虚拟环境
uv venv
source .venv/bin/activate

# 安装依赖
uv pip install -r requirements.txt

# 或使用sync（基于pyproject.toml）
uv sync
```

**使用pip**:
```bash
# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

**检查依赖是否安装完整**:
```bash
python check_dependencies.py
```

**注意**: 
- 如果遇到依赖安装问题，请参考 `DEPENDENCIES.md` 获取详细安装指南
- 如果使用UV，请参考 `UV_GUIDE.md` 和 `UV_INSTALL.md`

### 2. 配置环境变量

创建 `.env` 文件：

```env
PROMETHEUS_ENDPOINT=http://localhost:9090
OPENAI_API_KEY=your-api-key
SILICONFLOW_API_KEY=your-api-key
VECTOR_STORE_PATH=./vector_store
KNOWLEDGE_BASE_PATH=./knowledge_base
```

### 3. 运行示例

```bash
python examples/usage_examples.py
```

## 功能特性

### 第1部分：基础ReAct智能体
- 将现有MCP工具封装为LangChain工具
- 使用LangGraph构建ReAct循环
- 支持工具调用和推理交替进行

### 第2部分：健壮工具设计
- `find_relevant_metrics`: 基于RAG的指标搜索
- `find_correlated_metrics`: 基于CoFlux方法的指标相关性分析
- `get_service_dependencies`: 服务依赖关系查询

### 第3部分：RAG知识库
- 索引历史事件报告和RCA文档
- 索引Runbooks和故障排除指南
- 支持多模态RAG（架构图和表格）

### 第4部分：高级推理框架
- Reflexion循环：自我评估和改进
- 轨迹自洽性（TSC）：多轨迹并行运行和聚合
- Flow-of-Action：基于SOP的指导工作流

### 第5部分：多智能体架构
- Sherlock架构：专业智能体集群
- OrchestratorAgent：任务路由和综合
- 专业智能体：ObservabilityAgent, DiagnosticAgent, PersistenceAgent, KnowledgeAgent

### 第6部分：结构化输出
- Pydantic RCA报告模型
- 强制结构化输出
- 自我完善的反馈循环

## 使用指南

详细的使用指南请参考以下文档：

- `USAGE.md` - 完整使用指南
- `RCA_DIAGNOSIS_GUIDE.md` - RCA诊断服务使用指南
- `DIAGNOSIS_FLOW.md` - 诊断流程详解
- `TECH_ROADMAP.md` - 技术路线说明
- `ARCHITECTURE.md` - 架构设计文档

## 实现状态

✅ **实现完整度: 98%**

- ✅ 第1部分：基础ReAct智能体 - 100%
- ✅ 第2部分：健壮工具设计 - 100%（RAG索引和候选获取已完善）
- ✅ 第3部分：RAG知识库 - 95%（核心功能完整）
- ✅ 第4部分：高级推理框架 - 100%
- ✅ 第5部分：多智能体架构 - 90%（核心架构完整）
- ✅ 第6部分：结构化输出 - 100%

详细的一致性检查请参考 `CONSISTENCY_CHECK.md` 和 `IMPLEMENTATION_REVIEW.md`。

## 快速测试

```bash
# 测试集成
python test_integration.py

# 测试RCA诊断服务
python rca_diagnosis_service.py

# 使用命令行工具
python main.py --mode structured --query "服务延迟飙升"
```

## 许可证

MIT License
