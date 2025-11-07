"""Setup script for AIOps agents."""
from setuptools import setup, find_packages

setup(
    name="aiops-agents",
    version="0.1.0",
    description="AIOps Root Cause Analysis Agent Framework",
    author="Your Name",
    packages=find_packages(),
    install_requires=[
        "langchain>=0.1.0",
        "langchain-core>=0.1.0",
        "langchain-openai>=0.0.5",
        "langchain-community>=0.0.20",
        "langchain-text-splitters>=0.0.1",
        "langgraph>=0.0.20",
        "pydantic>=2.0.0",
        "pydantic-settings>=2.0.0",
        "faiss-cpu>=1.7.4",
        "openai>=1.12.0",
        "numpy>=1.24.0",
        "pytz>=2024.1",
        "python-dateutil>=2.8.2",
        "requests>=2.31.0",
        "httpx>=0.25.0",
        "python-dotenv>=1.0.0",
    ],
    python_requires=">=3.8",
)

