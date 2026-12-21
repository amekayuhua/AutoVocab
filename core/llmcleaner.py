import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from openai import OpenAI

from utils.logger import logger
from .base import BaseCleaner
from .spacycleaner import SpacyCleaner


SPACY_FALLBACK_FAILURE_RATIO = 0.5


class LLMCleaner(BaseCleaner):
    def __init__(self) -> None:
        super().__init__()
        self.base_url = self.config.llm_config.base_url
        self.api_key = self.config.llm_config.api_key
        self.model = self.config.llm_config.model
        self.temperature = self.config.llm_config.temperature
        self.timeout = self.config.llm_config.timeout
        self.max_workers = self.config.llm_config.max_workers

        self.client = OpenAI(base_url=self.base_url, api_key=self.api_key)
        
        self.prompt_path = self.workspace / "config" / "system_prompt.txt"
    
    def _get_system_prompt(self) -> str:
        """
        读取外部的系统提示词文件。
        """
        if self.prompt_path.exists():
            with open(self.prompt_path, "r", encoding="utf-8") as f:
                return f.read().strip()
        else:
            logger.warning(f"未找到提示词文件: {self.prompt_path}，将使用系统默认提示词。")
            return (
                "You are a pure NLP lemmatization API. "
                "Output ONLY a valid JSON object mapping original words to their lemmas. "
                "Do not lemmatize pronouns. Keep phrase structures intact."
            )
        
    def _process_single_task(self, task: dict, system_prompt: str) -> dict:
        """
        线程工作函数：处理单个任务区块，内置重试机制
        """
        raw_words = task.get("raw_words", [])
        sentence = task.get("sentence", "")

        if not raw_words:
            return {"cleaned_mapping": {}, "sentence": sentence}

        user_content = json.dumps({
            "target_words": raw_words,
            "context_sentence": sentence
        }, ensure_ascii=False)

        max_retries = 3  # 最大重试次数

        for attempt in range(max_retries):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_content}
                    ],
                    response_format={"type": "json_object"},
                    temperature=self.temperature,
                    timeout=self.timeout
                )
                
                result_text = response.choices[0].message.content.strip()
                cleaned_mapping = json.loads(result_text)
                
                # 如果成功，直接 return，打断重试循环
                return {
                    "cleaned_mapping": cleaned_mapping,
                    "sentence": sentence
                }
                
            except Exception as e:
                if attempt < max_retries - 1:
                    # 指数退避策略：失败后分别等待 2秒, 4秒 再重试
                    wait_time = 2 ** (attempt + 1)
                    logger.warning(f"网络抖动，区块清洗失败 | 单词: {raw_words} | 报错: {e} | {wait_time}秒后进行第 {attempt + 2} 次重试...")
                    time.sleep(wait_time)
                else:
                    logger.error(f"区块清洗彻底失败 (已达最大重试次数 {max_retries} 次) | 单词: {raw_words} | 最终报错: {e}")
        
        # 降级容错机制：只有当 3 次全部失败后，才会走到这一步
        logger.warning(f"触发降级容错: 将 {raw_words} 直接作为原型返回。")
        fallback_mapping = {w: w for w in raw_words}
        return {
            "cleaned_mapping": fallback_mapping,
            "sentence": sentence,
            "_llm_failed": True,
        }

    def clean_words(self, task_list: list) -> list:
        if not task_list:
            return []
            
        logger.info(f"LLMCleaner 开始并发清洗，共 {len(task_list)} 个任务，最大并发线程: {self.max_workers}...")
        result_list = []
        
        # 在主线程中一次性读取提示词，避免多线程重复执行文件 IO
        system_prompt = self._get_system_prompt()
        
        # 开启线程池进行调度
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # 任务投递
            future_to_task = {
                executor.submit(self._process_single_task, task, system_prompt): task 
                for task in task_list
            }
            
            # 乱序收割：先完成的先处理
            for future in as_completed(future_to_task):
                try:
                    result = future.result()
                    result_list.append(result)
                except Exception as e:
                    logger.error(f"线程执行发生致命异常: {e}")
                    task = future_to_task[future]
                    result_list.append({
                        "cleaned_mapping": {
                            word: word for word in task.get("raw_words", [])
                        },
                        "sentence": task.get("sentence", ""),
                        "_llm_failed": True,
                    })

        failed_count = sum(
            bool(result.pop("_llm_failed", False)) for result in result_list
        )
        failure_ratio = failed_count / len(task_list)
        if failure_ratio >= SPACY_FALLBACK_FAILURE_RATIO:
            logger.warning(
                f"LLM 清洗失败比例达到 {failure_ratio:.0%} "
                f"({failed_count}/{len(task_list)})，改用 spaCy 重新清洗整批任务。"
            )
            return SpacyCleaner().clean_words(task_list)

        logger.info(f"LLMCleaner 并发清洗完成，成功处理 {len(result_list)} 个区块。")
        return result_list
    
if __name__ == "__main__":
    
# 1. 初始化清洗器 (触发加载模型)
    cleaner = LLMCleaner()
    
    # 2. 执行第一步：解析区块 (Map)
    task_list = cleaner.txt_processor()
    
    # 3. 执行第二步：清洗单词 (Execute)
    result_list = cleaner.clean_words(task_list)
    print(result_list)
    
    # 4. 执行第三步：聚合与归档 (Reduce)
    # cleaner.aggregation(result_list)