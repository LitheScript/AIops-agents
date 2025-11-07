"""Part 3: RAG knowledge base for AIOps."""
from langchain.tools import tool
from langchain_community.document_loaders import (
    JSONLoader,
    TextLoader,
    UnstructuredMarkdownLoader,
)
from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings
from langchain_core.documents import Document
from typing import List, Dict, Any, Optional
import json
import os
from pathlib import Path

from ...mcp_tools.config import Settings


# Global settings and vector store
_settings: Optional[Settings] = None
_vector_store: Optional[FAISS] = None


def initialize_rag_tools(settings: Settings):
    """Initialize RAG tools with settings."""
    global _settings, _vector_store
    _settings = settings
    
    # Initialize embeddings
    embeddings = OpenAIEmbeddings(
        model=settings.embedding_model,
        openai_api_key=settings.openai_api_key or settings.siliconflow_api_key,
    )
    
    # Load or create vector store
    vector_store_path = os.path.join(settings.vector_store_path, "faiss_index")
    if os.path.exists(vector_store_path):
        _vector_store = FAISS.load_local(
            vector_store_path,
            embeddings,
            allow_dangerous_deserialization=True
        )
    else:
        # Create empty vector store
        _vector_store = FAISS.from_texts(
            ["Initial document"],
            embeddings
        )
        # Remove initial document
        _vector_store.delete([_vector_store.index.ntotal - 1])


@tool
def query_aiops_knowledge_base(
    query: str,
    k: int = 5,
    filter_metadata: Optional[Dict[str, Any]] = None
) -> str:
    """
    查询AIOps知识库，检索历史事件、Runbooks、SOPs和架构文档。
    这是智能体的"经验"来源，帮助区分相关性和因果性。
    
    Args:
        query: 自然语言查询（例如 "database connection pool issues", "payment service high latency"）
        k: 返回的文档数量
        filter_metadata: 可选的元数据过滤（例如 {"service": "payment", "incident_type": "HighLatency"}）
    
    Returns:
        检索到的相关文档摘要，格式化为字符串
    """
    if _settings is None or _vector_store is None:
        raise RuntimeError("RAG tools not initialized. Call initialize_rag_tools() first.")
    
    # Perform similarity search
    if filter_metadata:
        # In production, use proper metadata filtering
        # For now, perform regular search
        docs = _vector_store.similarity_search(query, k=k)
    else:
        docs = _vector_store.similarity_search(query, k=k)
    
    # Format results
    results = []
    for i, doc in enumerate(docs, 1):
        content = doc.page_content
        metadata = doc.metadata
        results.append(
            f"[Document {i}]\n"
            f"Source: {metadata.get('source', 'unknown')}\n"
            f"Type: {metadata.get('type', 'unknown')}\n"
            f"Content: {content[:500]}...\n"
        )
    
    return "\n\n".join(results)


def index_incident_reports(reports_path: str):
    """
    索引历史事件报告和RCA文档。
    
    Args:
        reports_path: 事件报告文件路径（JSON格式）
    """
    if _settings is None or _vector_store is None:
        raise RuntimeError("RAG tools not initialized.")
    
    # Load incident reports
    if reports_path.endswith('.json'):
        loader = JSONLoader(
            file_path=reports_path,
            jq_schema='.[]',
            text_content=False
        )
        docs = loader.load()
    else:
        # Assume directory of JSON files
        docs = []
        for json_file in Path(reports_path).glob("*.json"):
            loader = JSONLoader(
                file_path=str(json_file),
                jq_schema='.[]',
                text_content=False
            )
            docs.extend(loader.load())
    
    # Add metadata and split
    processed_docs = []
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200
    )
    
    for doc in docs:
        # Extract metadata from JSON
        content = doc.page_content
        try:
            data = json.loads(content)
            metadata = {
                "type": "incident_report",
                "incident_id": data.get("incident_id", "unknown"),
                "service": data.get("service_affected", "unknown"),
                "start_time": data.get("incident_start_time", ""),
                "source": doc.metadata.get("source", "unknown"),
            }
            # Combine text fields
            text_content = f"""
            Incident ID: {data.get('incident_id', '')}
            Service: {data.get('service_affected', '')}
            Description: {data.get('description', '')}
            Root Cause Analysis: {data.get('root_cause_analysis', '')}
            Resolution: {data.get('resolution', '')}
            """
        except Exception:
            metadata = {"type": "incident_report", "source": doc.metadata.get("source", "unknown")}
            text_content = content
        
        # Split document
        chunks = text_splitter.split_text(text_content)
        for chunk in chunks:
            processed_docs.append(Document(page_content=chunk, metadata=metadata))
    
    # Add to vector store
    if processed_docs:
        embeddings = OpenAIEmbeddings(
            model=_settings.embedding_model,
            openai_api_key=_settings.openai_api_key or _settings.siliconflow_api_key,
        )
        new_store = FAISS.from_documents(processed_docs, embeddings)
        _vector_store.merge_from(new_store)
        
        # Save updated vector store
        vector_store_path = os.path.join(_settings.vector_store_path, "faiss_index")
        _vector_store.save_local(vector_store_path)


def index_runbooks(runbooks_path: str):
    """
    索引Runbooks和故障排除指南。
    
    Args:
        runbooks_path: Runbook文件路径（Markdown格式）
    """
    if _settings is None or _vector_store is None:
        raise RuntimeError("RAG tools not initialized.")
    
    # Load runbooks
    if runbooks_path.endswith('.md'):
        loader = UnstructuredMarkdownLoader(runbooks_path)
        docs = loader.load()
    else:
        # Assume directory of markdown files
        docs = []
        for md_file in Path(runbooks_path).glob("*.md"):
            loader = UnstructuredMarkdownLoader(str(md_file))
            docs.extend(loader.load())
    
    # Split using markdown header splitter
    headers_to_split_on = [
        ("#", "Header 1"),
        ("##", "Header 2"),
        ("###", "Header 3"),
    ]
    markdown_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=headers_to_split_on
    )
    
    processed_docs = []
    for doc in docs:
        # Split by headers
        chunks = markdown_splitter.split_text(doc.page_content)
        for chunk in chunks:
            metadata = {
                "type": "runbook",
                "source": doc.metadata.get("source", "unknown"),
                **chunk.metadata  # Include header metadata
            }
            processed_docs.append(Document(page_content=chunk.page_content, metadata=metadata))
    
    # Add to vector store
    if processed_docs:
        embeddings = OpenAIEmbeddings(
            model=_settings.embedding_model,
            openai_api_key=_settings.openai_api_key or _settings.siliconflow_api_key,
        )
        new_store = FAISS.from_documents(processed_docs, embeddings)
        _vector_store.merge_from(new_store)
        
        # Save updated vector store
        vector_store_path = os.path.join(_settings.vector_store_path, "faiss_index")
        _vector_store.save_local(vector_store_path)


def index_architecture_diagrams(diagrams_path: str):
    """
    索引架构图和设计文档（多模态RAG）。
    对于图像，使用多模态LLM生成文本描述，然后索引描述。
    
    Args:
        diagrams_path: 架构图文件路径
    """
    if _settings is None or _vector_store is None:
        raise RuntimeError("RAG tools not initialized.")
    
    # This is a placeholder for multi-modal RAG
    # In production, use:
    # 1. Unstructured or LlamaParse to extract text, tables, and images
    # 2. Send images to multi-modal LLM (GPT-4o) for description
    # 3. Index the descriptions with links to original images
    
    # For now, just index any text files found
    processed_docs = []
    for txt_file in Path(diagrams_path).glob("*.txt"):
        loader = TextLoader(str(txt_file))
        docs = loader.load()
        for doc in docs:
            metadata = {
                "type": "architecture_diagram",
                "source": str(txt_file),
            }
            processed_docs.append(Document(page_content=doc.page_content, metadata=metadata))
    
    if processed_docs:
        embeddings = OpenAIEmbeddings(
            model=_settings.embedding_model,
            openai_api_key=_settings.openai_api_key or _settings.siliconflow_api_key,
        )
        new_store = FAISS.from_documents(processed_docs, embeddings)
        _vector_store.merge_from(new_store)
        
        vector_store_path = os.path.join(_settings.vector_store_path, "faiss_index")
        _vector_store.save_local(vector_store_path)


__all__ = [
    "initialize_rag_tools",
    "query_aiops_knowledge_base",
    "index_incident_reports",
    "index_runbooks",
    "index_architecture_diagrams",
]

