import logging
import os
import sys

def setup_logging():
    log_dir = os.path.join(os.path.dirname(__file__), "..", "logs")
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
    
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.FileHandler(os.path.join(log_dir, "app.log"), encoding="utf-8"),
            logging.StreamHandler(sys.stdout)
        ]
    )

def split_text(text, limit_cn=5000, limit_en=10000):
    """
    Split text into chunks.
    Simple heuristic: 1 CN char ~ 2 EN chars width-wise, but user specified counts.
    We'll use a conservative limit.
    """
    chunks = []
    current_chunk = ""
    current_len_cn = 0
    current_len_en = 0
    
    for char in text:
        is_cn = '\u4e00' <= char <= '\u9fff'
        if is_cn:
            current_len_cn += 1
        else:
            current_len_en += 1
            
        if current_len_cn > limit_cn or current_len_en > limit_en:
            chunks.append(current_chunk)
            current_chunk = ""
            current_len_cn = 0
            current_len_en = 0
            if is_cn:
                current_len_cn = 1
            else:
                current_len_en = 1
        
        current_chunk += char
        
    if current_chunk:
        chunks.append(current_chunk)
        
    return chunks
