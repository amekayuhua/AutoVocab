import spacy
import sys

from .base import BaseCleaner
from utils.logger import logger


class SpacyCleaner(BaseCleaner):
    def __init__(self) -> None:
        super().__init__()
        logger.info("正在初始化 SpacyCleaner 并加载 en_core_web_sm 模型，请稍候...")
        try:
            self.nlp = spacy.load("en_core_web_sm")
            logger.info("spaCy 模型加载成功。")
        except OSError:
            logger.error("未找到 spaCy 的 en_core_web_sm 模型。")
            logger.info("请先在终端虚拟环境中运行: python -m spacy download en_core_web_sm")
            sys.exit(1)
            
    def _get_prototype(self, text: str) -> str:
        """保持原有的基础清洗逻辑，仅豁免代词"""
        doc = self.nlp(text)
        lemmas = []
        for token in doc:
            if token.pos_ == "PRON":
                lemmas.append(token.text.lower())
            else:
                lemmas.append(token.lemma_.lower())
        return " ".join(lemmas)
    
    def clean_words(self, task_list: list) -> list:
        if not task_list:
            return []
            
        logger.info(f"SpacyCleaner 开始清洗 {len(task_list)} 个任务区块...")
        result_list = []
        
        for task in task_list:
            raw_words = task.get("raw_words", [])
            sentence = task.get("sentence", "")
            
            cleaned_mapping = {}
            for word in raw_words:
                cleaned_mapping[word] = self._get_prototype(word)
                
            result_list.append({
                "cleaned_mapping": cleaned_mapping,
                "sentence": sentence
            })
            
        logger.info("SpacyCleaner 清洗完成。")
        return result_list
    
if __name__ == "__main__":
    
# 1. 初始化清洗器 (触发加载模型)
    cleaner = SpacyCleaner()
    
    # 2. 执行第一步：解析区块 (Map)
    task_list = cleaner.txt_processor()
    
    # 3. 执行第二步：清洗单词 (Execute)
    result_list = cleaner.clean_words(task_list)
    print(result_list)
    
    # 4. 执行第三步：聚合与归档 (Reduce)
    # cleaner.aggregation(result_list)