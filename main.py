from config.settings import config
from utils.logger import logger
from core.spacycleaner import SpacyCleaner
from core.llmcleaner import LLMCleaner

CLEANER_REGISTRY = {
    "llm": LLMCleaner,
    "spacy": SpacyCleaner
}

def run_cleaning_pipeline():
    """
    通用清洗流水线入口。
    """
    method = config.clean_method.lower()
    logger.info(f"=== 初始化清洗流水线 | 当前引擎: {method.upper()} ===")

    cleaner_class = CLEANER_REGISTRY.get(method)
    
    if not cleaner_class:
        logger.warning(f"配置了未知的清洗引擎 '{method}'，将自动回退到默认引擎: SPACY")
        cleaner_class = SpacyCleaner
        
    # 统一进行实例化
    cleaner = cleaner_class()
    
    # 3. 统一调度执行
    try:
        # 第一步：解析区块 (Map)
        task_list = cleaner.txt_processor()
        
        if not task_list:
            logger.info("任务队列为空，流水线提前结束。")
            return
            
        # 第二步：执行清洗 (Execute)
        result_list = cleaner.clean_words(task_list)
        
        # 第三步：聚合归档 (Reduce)
        cleaner.aggregate(result_list)
        
        logger.info("=== 清洗流水线全部执行完毕 ===")
        
    except Exception as e:
        logger.error(f"流水线执行过程中发生未捕获的严重异常: {e}", exc_info=True)

if __name__ == "__main__":
    run_cleaning_pipeline()