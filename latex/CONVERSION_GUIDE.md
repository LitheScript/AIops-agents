# Word文档转LaTeX指南

## 📋 转换工具

### 方法1: 使用pandoc（推荐）

#### 安装pandoc

**macOS (使用Homebrew):**
```bash
brew install pandoc
```

**如果网络有问题:**
```bash
# 清除代理
unset http_proxy https_proxy HTTP_PROXY HTTPS_PROXY

# 或使用国内镜像
export HOMEBREW_BOTTLE_DOMAIN=https://mirrors.tuna.tsinghua.edu.cn/homebrew-bottles
brew install pandoc
```

**其他系统:**
- 访问 https://pandoc.org/installing.html
- 下载对应系统的安装包

#### 使用转换脚本

```bash
cd latex
./convert_docx_to_tex.sh
```

#### 手动转换命令

```bash
pandoc "前期合作报告_20251107(1).docx" \
    -o "前期合作报告_20251107.tex" \
    --wrap=none \
    --standalone \
    --toc \
    --latex-engine=xelatex \
    -V CJKmainfont="Songti SC"
```

### 方法2: 使用在线工具

1. 访问 https://pandoc.org/try/
2. 上传Word文档
3. 选择输出格式为LaTeX
4. 下载转换后的文件

### 方法3: 使用Python库

```bash
# 安装依赖
pip install python-docx pandoc

# 转换（需要编写Python脚本）
python convert_docx.py
```

## 🔧 转换后处理

转换后的LaTeX文件可能需要：

1. **调整中文支持**
   - 确保使用`xelatex`编译器
   - 添加`ctex`包或`xeCJK`包

2. **合并到现有文档**
   - 可以将内容复制到`readme.tex`中
   - 或作为独立的章节

3. **格式调整**
   - 检查表格格式
   - 调整图片引用路径
   - 统一字体和样式

## 📝 注意事项

- Word文档中的复杂格式可能无法完美转换
- 图片需要单独提取并转换格式
- 表格可能需要手动调整
- 中文文档必须使用`xelatex`编译器

