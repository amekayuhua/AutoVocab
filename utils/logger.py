import logging
import sys
from config.settings import config


LOG_FILE = config.output / "autovocab.log"

config.output.mkdir(parents=True, exist_ok=True)

def _setup_logger(name="AutoVocab"):
    """
    初始化并配置 Logger
    """
    logger = logging.getLogger(name)
    
    # 避免重复添加 Handler
    if not logger.handlers:
        logger.setLevel(logging.INFO)
        
        # 定义日志输出格式
        formatter = logging.Formatter(
            fmt="[%(levelname)s] %(asctime)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
        
        # 1. 控制台输出
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
        
        # 2. 文件输出
        file_handler = logging.FileHandler(LOG_FILE, encoding='utf-8')
        file_handler.setLevel(logging.INFO)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
        
    return logger

# 实例化全局唯一的 logger 对象供外部调用
logger = _setup_logger()