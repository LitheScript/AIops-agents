"""
异常检测算法模块

提供多种传统时序异常检测算法：
- MAD (Median Absolute Deviation)
- Isolation Forest
- Z-Score
- DBSCAN
- LSTM Autoencoder (可选)
"""
import logging
from typing import List, Tuple, Optional

logger = logging.getLogger(__name__)

# 尝试导入可选依赖
try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    HAS_NUMPY = False
    logger.warning("numpy未安装，异常检测算法可能无法正常工作")

try:
    import torch
    import torch.nn as nn
    HAS_TORCH = True
except ImportError:
    HAS_TORCH = False
    logger.warning("torch未安装，LSTM异常检测算法不可用")


def detect_anomalies_mad(
    values: List[float],
    timestamps: List[float],
    window: int = 30,
    threshold: float = 3.5
) -> List[Tuple[float, float, float]]:
    """
    使用MAD (Median Absolute Deviation) 算法检测异常
    
    Args:
        values: 时间序列值列表
        timestamps: 时间戳列表
        window: 滑动窗口大小
        threshold: 异常阈值（MAD分数的倍数）
        
    Returns:
        [(timestamp, value, score), ...] 异常点列表
    """
    if not HAS_NUMPY:
        raise ImportError("numpy未安装，无法使用MAD算法")
    
    if not values or len(values) != len(timestamps):
        return []
    
    n = len(values)
    scores = [0.0] * n
    eps = 1e-9
    
    for i in range(n):
        start = max(0, i - window)
        end = i  # past-only window
        segment = values[start:end] if end > start else values[:1]
        
        # 计算中位数
        med = np.median(segment)
        
        # 计算绝对偏差
        abs_dev = [abs(v - med) for v in segment]
        
        # 计算MAD
        mad = np.median(abs_dev) if abs_dev else 0.0
        
        # 计算异常分数
        denom = max(1.4826 * mad, eps)
        scores[i] = abs(values[i] - med) / denom
    
    # 标记异常点
    anomalies = []
    for ts, val, score in zip(timestamps, values, scores):
        if score > threshold:
            anomalies.append((ts, val, score))
    
    return anomalies


def detect_anomalies_isolation_forest(
    values: List[float],
    timestamps: List[float],
    contamination: float = 0.1,
    n_estimators: int = 100
) -> List[Tuple[float, float, float]]:
    """
    使用Isolation Forest算法检测异常
    
    Args:
        values: 时间序列值列表
        timestamps: 时间戳列表
        contamination: 异常比例（0-1）
        n_estimators: 树的数量
        
    Returns:
        [(timestamp, value, score), ...] 异常点列表
    """
    if not HAS_SKLEARN:
        logger.warning("sklearn未安装，无法使用Isolation Forest")
        return []
    
    if not values or len(values) != len(timestamps):
        return []
    
    # 准备数据（需要2D数组）
    # 使用值和索引作为特征
    X = np.array([[v, i] for i, v in enumerate(values)])
    
    # 标准化
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    
    # 训练Isolation Forest
    iso_forest = IsolationForest(
        contamination=contamination,
        n_estimators=n_estimators,
        random_state=42
    )
    predictions = iso_forest.fit_predict(X_scaled)
    scores = iso_forest.score_samples(X_scaled)
    
    # 标记异常点（-1表示异常）
    anomalies = []
    for ts, val, pred, score in zip(timestamps, values, predictions, scores):
        if pred == -1:
            # 将score转换为正数（score越小越异常）
            anomaly_score = abs(score)
            anomalies.append((ts, val, anomaly_score))
    
    return anomalies


def detect_anomalies_zscore(
    values: List[float],
    timestamps: List[float],
    window: int = 30,
    threshold: float = 3.0
) -> List[Tuple[float, float, float]]:
    """
    使用Z-Score算法检测异常
    
    Args:
        values: 时间序列值列表
        timestamps: 时间戳列表
        window: 滑动窗口大小
        threshold: Z-Score阈值
        
    Returns:
        [(timestamp, value, score), ...] 异常点列表
    """
    if not HAS_NUMPY:
        raise ImportError("numpy未安装，无法使用Z-Score算法")
    
    if not values or len(values) != len(timestamps):
        return []
    
    n = len(values)
    z_scores = []
    
    for i in range(n):
        start = max(0, i - window)
        end = i  # past-only window
        segment = values[start:end] if end > start else values[:1]
        
        if len(segment) < 2:
            z_scores.append(0.0)
            continue
        
        # 计算均值和标准差
        mean = np.mean(segment)
        std = np.std(segment)
        
        if std < 1e-9:
            z_scores.append(0.0)
        else:
            z_score = abs((values[i] - mean) / std)
            z_scores.append(z_score)
    
    # 标记异常点
    anomalies = []
    for ts, val, z_score in zip(timestamps, values, z_scores):
        if z_score > threshold:
            anomalies.append((ts, val, z_score))
    
    return anomalies


def detect_anomalies_dbscan(
    values: List[float],
    timestamps: List[float],
    eps: float = 0.5,
    min_samples: int = 5
) -> List[Tuple[float, float, float]]:
    """
    使用DBSCAN聚类算法检测异常
    
    Args:
        values: 时间序列值列表
        timestamps: 时间戳列表
        eps: DBSCAN的eps参数
        min_samples: DBSCAN的min_samples参数
        
    Returns:
        [(timestamp, value, score), ...] 异常点列表
    """
    if not HAS_SKLEARN:
        logger.warning("sklearn未安装，无法使用DBSCAN")
        return []
    
    if not values or len(values) != len(timestamps):
        return []
    
    # 准备数据（使用值和时间索引作为特征）
    X = np.array([[v, i] for i, v in enumerate(values)])
    
    # 标准化
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    
    # DBSCAN聚类
    dbscan = DBSCAN(eps=eps, min_samples=min_samples)
    labels = dbscan.fit_predict(X_scaled)
    
    # 标记异常点（-1表示噪声点/异常）
    anomalies = []
    for ts, val, label in zip(timestamps, values, labels):
        if label == -1:
            # 计算到最近簇的距离作为异常分数
            # 简化处理：使用值的偏差
            mean_val = np.mean(values)
            std_val = np.std(values)
            if std_val > 1e-9:
                score = abs((val - mean_val) / std_val)
            else:
                score = abs(val - mean_val)
            anomalies.append((ts, val, score))
    
    return anomalies


def detect_anomalies_lstm(
    values: List[float],
    timestamps: List[float],
    window_size: int = 10,
    threshold_percentile: float = 95.0
) -> List[Tuple[float, float, float]]:
    """
    使用LSTM Autoencoder检测异常（需要torch）
    
    Args:
        values: 时间序列值列表
        timestamps: 时间戳列表
        window_size: LSTM窗口大小
        threshold_percentile: 重构误差的百分位数阈值
        
    Returns:
        [(timestamp, value, score), ...] 异常点列表
    """
    if not HAS_NUMPY:
        raise ImportError("numpy未安装，无法使用LSTM异常检测")
    
    if not HAS_TORCH:
        logger.warning("torch未安装，无法使用LSTM异常检测")
        return []
    
    if not values or len(values) != len(timestamps):
        return []
    
    if len(values) < window_size * 2:
        logger.warning(f"数据点太少（{len(values)}），无法使用LSTM（需要至少{window_size * 2}个点）")
        return []
    
    # 简化实现：使用简单的重构误差
    # 实际应用中应该训练LSTM Autoencoder
    # 这里使用滑动平均作为简单的"重构"
    reconstructed = []
    for i in range(len(values)):
        start = max(0, i - window_size)
        end = i
        if end > start:
            recon_val = np.mean(values[start:end])
        else:
            recon_val = values[i]
        reconstructed.append(recon_val)
    
    # 计算重构误差
    reconstruction_errors = [abs(v - r) for v, r in zip(values, reconstructed)]
    
    # 计算阈值
    threshold = np.percentile(reconstruction_errors, threshold_percentile)
    
    # 标记异常点
    anomalies = []
    for ts, val, error in zip(timestamps, values, reconstruction_errors):
        if error > threshold:
            # 归一化分数
            max_error = max(reconstruction_errors) if reconstruction_errors else 1.0
            score = error / max_error if max_error > 0 else 0.0
            anomalies.append((ts, val, score))
    
    return anomalies


# 算法注册表
DETECTORS = {
    "mad": detect_anomalies_mad,
    "isolation_forest": detect_anomalies_isolation_forest,
    "zscore": detect_anomalies_zscore,
    "dbscan": detect_anomalies_dbscan,
    "lstm": detect_anomalies_lstm,
}


def detect_anomalies(
    values: List[float],
    timestamps: List[float],
    method: str = "mad",
    **kwargs
) -> List[Tuple[float, float, float]]:
    """
    统一的异常检测接口
    
    Args:
        values: 时间序列值列表
        timestamps: 时间戳列表
        method: 检测方法（"mad", "isolation_forest", "zscore", "dbscan", "lstm"）
        **kwargs: 算法特定参数
        
    Returns:
        [(timestamp, value, score), ...] 异常点列表
    """
    if method not in DETECTORS:
        logger.warning(f"未知的检测方法: {method}，使用MAD")
        method = "mad"
    
    detector = DETECTORS[method]
    
    try:
        return detector(values, timestamps, **kwargs)
    except Exception as e:
        logger.error(f"异常检测失败 ({method}): {e}", exc_info=True)
        # 回退到MAD
        if method != "mad":
            logger.info("回退到MAD算法")
            return detect_anomalies_mad(values, timestamps)
        return []

