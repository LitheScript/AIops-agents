"""检查所有依赖是否正确安装"""
import sys

print("=" * 80)
print("依赖检查工具")
print("=" * 80)

missing_deps = []
installed_deps = []

# 核心依赖
deps = {
    "langchain": "langchain",
    "langchain-core": "langchain_core",
    "langchain-openai": "langchain_openai",
    "langchain-community": "langchain_community",
    "langchain-text-splitters": "langchain_text_splitters",
    "langgraph": "langgraph",
    "pydantic": "pydantic",
    "pydantic-settings": "pydantic_settings",
    "faiss-cpu": "faiss",
    "openai": "openai",
    "numpy": "numpy",
    "pandas": "pandas",
    "pytz": "pytz",
    "python-dateutil": "dateutil",
    "requests": "requests",
    "httpx": "httpx",
    "python-dotenv": "dotenv",
    "unstructured": "unstructured",
    "pypdf": "pypdf",
}

print("\n检查依赖包...")
print("-" * 80)

for package_name, import_name in deps.items():
    try:
        __import__(import_name)
        installed_deps.append(package_name)
        print(f"✅ {package_name:30s} - 已安装")
    except ImportError:
        missing_deps.append(package_name)
        print(f"❌ {package_name:30s} - 未安装")

print("\n" + "=" * 80)
print("检查结果")
print("=" * 80)

if missing_deps:
    print(f"\n⚠️  缺少 {len(missing_deps)} 个依赖包:")
    for dep in missing_deps:
        print(f"   - {dep}")
    
    print(f"\n💡 安装命令:")
    print(f"   pip install {' '.join(missing_deps)}")
    print(f"\n   或安装所有依赖:")
    print(f"   pip install -r requirements.txt")
else:
    print("\n✅ 所有依赖都已正确安装！")

print(f"\n📊 统计:")
print(f"   - 已安装: {len(installed_deps)}/{len(deps)}")
print(f"   - 缺失: {len(missing_deps)}/{len(deps)}")

# 检查关键依赖的版本
print("\n" + "=" * 80)
print("关键依赖版本检查")
print("=" * 80)

version_checks = {
    "langchain": "langchain",
    "langchain-core": "langchain_core",
    "pydantic": "pydantic",
    "numpy": "numpy",
}

for package_name, import_name in version_checks.items():
    try:
        module = __import__(import_name)
        version = getattr(module, "__version__", "unknown")
        print(f"✅ {package_name:20s} - {version}")
    except ImportError:
        print(f"❌ {package_name:20s} - 未安装")

print("\n" + "=" * 80)

