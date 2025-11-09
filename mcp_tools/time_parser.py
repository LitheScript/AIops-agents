"""Time description parser for natural language time expressions."""
from datetime import datetime, timedelta
import re
import json
from typing import Tuple, Optional

try:
    import pytz
    HAS_PYTZ = True
except ImportError:
    HAS_PYTZ = False


def parse_time_description_with_llm(
    time_desc: str,
    llm_client=None,
    tz_name: str = "Asia/Shanghai"
) -> Optional[Tuple[float, float]]:
    """
    使用LLM解析自然语言时间描述。
    
    Args:
        time_desc: 自然语言时间描述
        llm_client: LLM客户端实例（需要有generate方法）
        tz_name: 时区名称
        
    Returns:
        如果成功，返回(start_timestamp, end_timestamp)，否则返回None
    """
    if llm_client is None:
        return None
    
    try:
        # 构建提示词（包含system和user消息）
        prompt = f"""你是一个时间解析专家，擅长将自然语言时间描述转换为Unix时间戳。

请将以下时间描述转换为Unix时间戳（秒）。

时间描述：{time_desc}
时区：{tz_name}（北京时间）
当前年份：2025年

请以JSON格式返回，包含以下字段：
- start_timestamp: 开始时间的Unix时间戳（秒）
- end_timestamp: 结束时间的Unix时间戳（秒）
- start_time_str: 开始时间的可读格式（YYYY-MM-DD HH:MM:SS）
- end_time_str: 结束时间的可读格式（YYYY-MM-DD HH:MM:SS）

重要提示：
1. 如果时间描述只包含月份和日期（如"10月22日"），请使用2025年
2. 如果时间描述包含时间范围（如"10月22日早上6点到8点"），请使用该范围
3. 如果时间描述只包含一个时间点（如"10月22日早上7点"），请设置一个合理的时间窗口（如前后1小时）

只返回JSON，不要其他内容。"""

        # 调用LLM的generate方法
        response_text = llm_client.generate(prompt)
        
        # 提取JSON
        json_match = re.search(r'\{[^}]+\}', response_text, re.DOTALL)
        if json_match:
            json_str = json_match.group(0)
            result = json.loads(json_str)
            
            start_ts = result.get("start_timestamp")
            end_ts = result.get("end_timestamp")
            
            if start_ts and end_ts:
                return (float(start_ts), float(end_ts))
        
        return None
        
    except Exception as e:
        print(f"Warning: LLM时间解析失败: {e}")
        return None


def parse_time_description(time_desc: str, tz_name: str = "Asia/Shanghai", llm_client=None) -> Tuple[float, float]:
    """
    Parse natural language time description to start and end timestamps.
    
    优先使用LLM解析，如果失败则回退到正则表达式。
    
    Examples:
        "10分钟前" -> (start_ts, end_ts)
        "2小时前" -> (start_ts, end_ts)
        "今天早上7点" -> (start_ts, end_ts)
        "10月22日早上6点到8点" -> (start_ts, end_ts)
        "10.22早上7点左右" -> (start_ts, end_ts)
    
    Args:
        time_desc: Natural language time description
        tz_name: Timezone name
        llm_client: Optional LLM client for more accurate parsing
        
    Returns:
        Tuple of (start_timestamp, end_timestamp) as Unix timestamps
    """
    # 优先使用LLM解析
    if llm_client is not None:
        llm_result = parse_time_description_with_llm(time_desc, llm_client, tz_name)
        if llm_result:
            return llm_result
    
    # 回退到正则表达式解析
    if HAS_PYTZ:
        tz = pytz.timezone(tz_name)
        now = datetime.now(tz)
    else:
        # Fallback to UTC if pytz not available
        now = datetime.now()
    
    # 清理输入
    time_desc = time_desc.strip()
    
    # 处理时间范围（如"10月22日早上6点到8点"）
    if '到' in time_desc or '-' in time_desc or '~' in time_desc:
        return _parse_time_range(time_desc, now, tz_name)
    
    # Pattern matching for Chinese time expressions
    patterns = [
        (r'(\d+)分钟前', lambda m: now - timedelta(minutes=int(m.group(1)))),
        (r'(\d+)小时前', lambda m: now - timedelta(hours=int(m.group(1)))),
        (r'(\d+)天前', lambda m: now - timedelta(days=int(m.group(1)))),
        (r'今天早上(\d+)点', lambda m: now.replace(hour=int(m.group(1)), minute=0, second=0, microsecond=0)),
        (r'昨天', lambda m: (now - timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)),
    ]
    
    # Try to match patterns
    for pattern, func in patterns:
        match = re.search(pattern, time_desc)
        if match:
            target_time = func(match)
            # Default window: 10 minutes before and after
            start_time = target_time - timedelta(minutes=5)
            end_time = target_time + timedelta(minutes=5)
            return start_time.timestamp(), end_time.timestamp()
    
    # Default: last 10 minutes
    end_time = now
    start_time = now - timedelta(minutes=10)
    return start_time.timestamp(), end_time.timestamp()


def _parse_time_range(time_desc: str, ref_time: datetime, tz_name: str = "Asia/Shanghai") -> Tuple[float, float]:
    """
    解析时间范围，如"10月22日早上6点到8点"
    """
    if HAS_PYTZ:
        tz = pytz.timezone(tz_name)
    else:
        tz = None
    
    # 提取日期部分
    # 根据当前时间判断年份：如果当前是2025年1月，那么"10月22日"应该是指2025年10月22日
    # 如果当前时间已经过了这个日期，则使用当前年份；否则使用当前年份
    year = ref_time.year
    month = ref_time.month
    day = ref_time.day
    
    # 匹配日期格式
    date_patterns = [
        (r'(\d{1,2})月(\d{1,2})日', lambda m: (int(m.group(1)), int(m.group(2)))),
        (r'(\d{1,2})\.(\d{1,2})', lambda m: (int(m.group(1)), int(m.group(2)))),
        (r'(\d{4})[-/](\d{1,2})[-/](\d{1,2})', lambda m: (int(m.group(2)), int(m.group(3)), int(m.group(1)))),
    ]
    
    for pattern, func in date_patterns:
        match = re.search(pattern, time_desc)
        if match:
            if len(match.groups()) == 3:  # year-month-day
                month, day, year = func(match)
            else:
                month, day = func(match)
                # 如果没有指定年份，使用当前年份（2025年）
                year = ref_time.year
            break
    
    # 提取开始时间
    start_hour = 0
    start_minute = 0
    
    start_patterns = [
        (r'早上(\d{1,2})点', lambda m: int(m.group(1))),
        (r'上午(\d{1,2})点', lambda m: int(m.group(1))),
        (r'(\d{1,2})点', lambda m: int(m.group(1))),
        (r'(\d{1,2})[:：](\d{1,2})', lambda m: (int(m.group(1)), int(m.group(2)))),
    ]
    
    for pattern, func in start_patterns:
        match = re.search(pattern, time_desc.split('到')[0])
        if match:
            if isinstance(func(match), tuple):
                start_hour, start_minute = func(match)
            else:
                start_hour = func(match)
            break
    
    # 提取结束时间
    end_hour = start_hour + 1  # 默认1小时
    end_minute = 0
    
    if '到' in time_desc:
        end_part = time_desc.split('到')[1]
        end_patterns = [
            (r'(\d{1,2})点', lambda m: int(m.group(1))),
            (r'(\d{1,2})[:：](\d{1,2})', lambda m: (int(m.group(1)), int(m.group(2)))),
        ]
        
        for pattern, func in end_patterns:
            match = re.search(pattern, end_part)
            if match:
                if isinstance(func(match), tuple):
                    end_hour, end_minute = func(match)
                else:
                    end_hour = func(match)
                break
    
    # 构建datetime对象
    try:
        if HAS_PYTZ and tz:
            start_dt = tz.localize(datetime(year, month, day, start_hour, start_minute, 0))
            end_dt = tz.localize(datetime(year, month, day, end_hour, end_minute, 0))
        else:
            start_dt = datetime(year, month, day, start_hour, start_minute, 0)
            end_dt = datetime(year, month, day, end_hour, end_minute, 0)
        
        return start_dt.timestamp(), end_dt.timestamp()
    except Exception:
        # 如果解析失败，返回默认值
        end_time = ref_time
        start_time = ref_time - timedelta(minutes=10)
        return start_time.timestamp(), end_time.timestamp()


def extract_time_from_description(
    description: str,
    tz_name: str = "Asia/Shanghai",
    llm_client=None
) -> Optional[Tuple[float, float]]:
    """
    从描述中提取时间信息。
    
    优先使用LLM提取，如果失败则回退到正则表达式。
    
    支持的模式：
    - "10月22日早上6点到8点"
    - "10.22早上7点左右"
    - "今天早上7点"
    - "2小时前"
    
    Args:
        description: 包含时间信息的描述文本
        tz_name: 时区名称
        llm_client: Optional LLM client for more accurate extraction
        
    Returns:
        如果找到时间信息，返回(start_timestamp, end_timestamp)，否则返回None
    """
    # 优先使用LLM提取
    if llm_client is not None:
        llm_result = parse_time_description_with_llm(description, llm_client, tz_name)
        if llm_result:
            return llm_result
    
    # 回退到正则表达式提取
    # 时间相关的关键词
    time_keywords = [
        r'\d+月\d+日',
        r'\d+\.\d+',
        r'\d+点',
        r'\d+小时前',
        r'\d+分钟前',
        r'今天',
        r'昨天',
        r'早上',
        r'上午',
        r'下午',
        r'晚上',
    ]
    
    # 检查是否包含时间信息
    has_time = any(re.search(pattern, description) for pattern in time_keywords)
    
    if not has_time:
        return None
    
    # 尝试提取时间描述
    # 提取包含时间信息的部分
    time_patterns = [
        r'(\d+月\d+日[^，。]*?到\d+点)',
        r'(\d+月\d+日[^，。]*?\d+点)',
        r'(\d+\.\d+[^，。]*?\d+点)',
        r'(今天[^，。]*?\d+点)',
        r'(\d+小时前)',
        r'(\d+分钟前)',
    ]
    
    for pattern in time_patterns:
        match = re.search(pattern, description)
        if match:
            time_desc = match.group(1)
            try:
                return parse_time_description(time_desc, tz_name, llm_client=None)  # 避免递归调用LLM
            except Exception:
                continue
    
    return None

