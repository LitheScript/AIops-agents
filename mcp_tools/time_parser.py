"""Time description parser for natural language time expressions."""
from datetime import datetime, timedelta
import re
from typing import Tuple, Optional

try:
    import pytz
    HAS_PYTZ = True
except ImportError:
    HAS_PYTZ = False


def parse_time_description(time_desc: str, tz_name: str = "Asia/Shanghai") -> Tuple[float, float]:
    """
    Parse natural language time description to start and end timestamps.
    
    Examples:
        "10分钟前" -> (start_ts, end_ts)
        "2小时前" -> (start_ts, end_ts)
        "今天早上7点" -> (start_ts, end_ts)
    
    Args:
        time_desc: Natural language time description
        tz_name: Timezone name
        
    Returns:
        Tuple of (start_timestamp, end_timestamp) as Unix timestamps
    """
    if HAS_PYTZ:
        tz = pytz.timezone(tz_name)
        now = datetime.now(tz)
    else:
        # Fallback to UTC if pytz not available
        now = datetime.now()
    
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

