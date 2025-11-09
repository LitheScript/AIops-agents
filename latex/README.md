# LaTeX文档编译说明

## 📋 文件说明

- `readme.tex` - LaTeX源文件（研究路线设计文档）
- `compile.sh` - 编译脚本
- `readme.pdf` - 编译生成的PDF文件（已忽略，不提交到git）

## 🚀 编译方法

### 方法1: 使用编译脚本（推荐）

```bash
cd latex
./compile.sh
```

### 方法2: 使用latexmk

```bash
cd latex
latexmk -xelatex -synctex=1 -interaction=nonstopmode readme.tex
```

### 方法3: 使用xelatex

```bash
cd latex
xelatex readme.tex
xelatex readme.tex  # 需要运行两次以生成目录
```

## 📝 注意事项

1. **必须使用xelatex编译器**：因为文档包含中文，不能使用pdflatex
2. **字体配置**：文档使用`ctex`包的`fontset=mac`选项，自动选择macOS系统字体
3. **临时文件**：编译产生的`.aux`, `.log`, `.out`等文件已配置在`.gitignore`中忽略

## 🔧 依赖要求

- TeX Live 2024 或更高版本
- ctex包（通常已包含在TeX Live中）
- xelatex编译器

## 📄 文档内容

文档描述了AIOps根因定位智能体的6个实现阶段：
1. 阶段1：快速启动 - 基础ReAct智能体实现
2. 阶段2：鲁棒工具设计 - AI友好原语
3. 阶段3：专家知识集成 - RAG与上下文
4. 阶段4：高级推理与验证 - 智能体"大脑"增强
5. 阶段5：扩展与专业化 - 多智能体"Sherlock"集群
6. 阶段6：生产就绪 - RCA报告与反馈循环

