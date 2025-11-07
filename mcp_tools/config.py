"""Configuration settings for AIOps agents."""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings."""
    
    # Prometheus settings
    prometheus_endpoint: str = "http://localhost:9090"
    
    # LLM settings
    siliconflow_api_key: Optional[str] = None
    siliconflow_base_url: str = "https://api.siliconflow.cn/v1"
    siliconflow_model: str = "deepseek-ai/DeepSeek-V2.5"
    openai_api_key: Optional[str] = None
    
    # ModelScope settings
    modelscope_api_key: Optional[str] = None
    modelscope_base_url: str = "https://api-inference.modelscope.cn/v1/chat/completions"
    modelscope_model: str = "Qwen/Qwen3-Next-80B-A3B-Thinking"
    
    # Cache settings
    cache_ttl_hours: int = 24
    
    # Vector store settings
    vector_store_path: str = "./vector_store"
    embedding_model: str = "text-embedding-3-small"
    
    # RAG settings
    knowledge_base_path: str = "./knowledge_base"
    
    # Agent settings
    max_iterations: int = 20
    temperature: float = 0.7
    max_tokens: int = 4096
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

