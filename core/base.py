from abc import ABC, abstractmethod
import json
import re
from datetime import datetime
import shutil

from config.settings import Config,config
from utils.logger import logger


class BaseCleaner(ABC):
    def __init__(self) -> None:
        self.config: Config = config
        self.workspace = config.workspace
        self.inbox = config.inbox
        self.output = config.output
        self.archive = config.archive
        self.catogory_id = config.category_id
        self.catogory_name = config.category_name
        
    def txt_processor(self):
        '''
        将inbox内的所有mxdx.txt整理为一个包含有word列表和sentence相互对应的结构
        用于clean_words处理
        [
            {
                "raw_words": ["scent", "eradicate"],
                "sentence": "The scent of... eradicated."
            }
        ]
        '''
        if not self.inbox.exists():
            logger.error(f"找不到指定的收件箱目录: {self.inbox}")
            return []
            
        # 遍历目录并过滤文件
        files_to_process = [
            f for f in self.inbox.iterdir() 
            if f.is_file() and f.suffix == '.txt' and f.name.lower() != 'temp.txt'
        ]
        
        if not files_to_process:
            logger.info(f"{self.inbox} 目录下没有需要处理的新文件。")
            return []
            
        task_list = []
        logger.info(f"开始解析 {self.inbox.name} 目录下的 {len(files_to_process)} 个文件...")
        
        for file_path in files_to_process:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                
            current_words_raw = []
            current_example_lines = []

            def save_block():
                """闭包函数：将当前收集到的区块打包进任务列表"""
                if not current_words_raw:
                    return
                # 保留原有换行符，将例句与中文翻译无缝衔接
                sentence = "\n".join(current_example_lines).strip()
                task_list.append({
                    "raw_words": current_words_raw,
                    "sentence": sentence
                })

            for line in lines:
                line = line.strip()
                if not line:
                    # 遇到空行，代表当前区块结束，进行打包
                    save_block()
                    current_words_raw = []
                    current_example_lines = []
                else:
                    if not current_words_raw:
                        # 块的第一行：单词行 (兼容中英文逗号)
                        raw_words = line.replace('，', ',').split(',')
                        current_words_raw = [w.strip() for w in raw_words if w.strip()]
                    else:
                        # 块的后续行：例句行
                        current_example_lines.append(line)
                        
            # 确保文件的最后一块即使没有空行结尾也能被正确打包
            save_block()
            
        logger.info(f"解析完成！共切分出 {len(task_list)} 个任务区块准备进行并发清洗。")
        return task_list       
        
    @abstractmethod
    def clean_words(self, task_list: list) -> list:
        """
        由子类实现单词清洗的逻辑
        e.g.
        输入一个带处理的单词例句列表
        输出一个所有单词均处理后的单词列表
        """
        pass
    
    def _archive(self):
        archive_count = 0
        current_date = datetime.now()
        default_y = current_date.strftime("%y") 
        default_m = str(current_date.month)     
        default_d = str(current_date.day)       
        
        for file_path in self.inbox.iterdir():
            if file_path.is_file() and file_path.suffix == '.txt' and file_path.name.lower() != 'temp.txt':
                old_name = file_path.name
                
                # 尝试从原文件名中解析年份、月份和日期
                match = re.match(r'^(?:y(\d+))?m(\d+)d(\d+)', old_name, re.IGNORECASE)
                if match:
                    y = match.group(1) if match.group(1) else default_y
                    m = match.group(2)
                    d = match.group(3)
                else:
                    # 如果文件名完全不规范，使用系统当前日期兜底
                    y, m, d = default_y, default_m, default_d

                # 构建目标目录: archive/y26/m9
                target_dir = self.archive / f"y{y}" / f"m{m}"
                target_dir.mkdir(parents=True, exist_ok=True)
                
                # 构建目标文件名
                new_name = f"y{y}m{m}d{d}.txt"
                dst_path = target_dir / new_name
                
                # 防覆盖与套娃保护：如果同一天处理了多个文件，或者多次跑脚本，自动加后缀
                counter = 1
                while dst_path.exists():
                    new_name = f"y{y}m{m}d{d}_{counter}.txt"
                    dst_path = target_dir / new_name
                    counter += 1
                    
                shutil.move(str(file_path), str(dst_path))
                archive_count += 1
                
        logger.info(f"安全归档完成，共将 {archive_count} 个原文件移至 archive 目录。")
                
    def aggregate(self, result_list: list) -> None:
        '''
        将 clean_words 处理得到的单词映射与对应的句子聚合并整理到 temp.txt 里供 pusher 推送
        成功生成 temp.txt 后，将 inbox 中的原文件安全归档至 archive
        '''
        if not result_list:
            logger.info("列表为空，没有需要聚合的数据。")
            return

        extracted_data = {}
        
        # 1. 遍历收集结果，执行 Reduce 聚合逻辑
        for item in result_list:
            mapping = item.get("cleaned_mapping", {})
            sentence = item.get("sentence", "")
            
            if not mapping or not sentence:
                continue
                
            for _, prototype_word in mapping.items():
                if not prototype_word:
                    continue
                    
                if prototype_word not in extracted_data:
                    extracted_data[prototype_word] = sentence
                else:
                    existing_sentence = extracted_data[prototype_word]
                    # 防重逻辑：如果这个例句已经存在于该单词的历史例句中，则跳过
                    if sentence not in existing_sentence:
                        # 使用排版分隔符拼接多个不同的例句
                        extracted_data[prototype_word] = f"{existing_sentence}\n\n---\n\n{sentence}"

        if not extracted_data:
            logger.warning("没有生成有效的单词与例句，原始笔记保留在 inbox 中。")
            return

        # 2. 将最终的字典数据导出为 JSON 临时文件
        temp_file_path = self.output / "temp.txt"
        temporary_path = temp_file_path.with_name(f"{temp_file_path.name}.tmp")
        try:
            with open(temporary_path, 'w', encoding='utf-8') as f:
                json.dump(extracted_data, f, ensure_ascii=False, indent=4)
            temporary_path.replace(temp_file_path)
            logger.info(f"聚合完成！共提取 {len(extracted_data)} 个独立原型，结果已保存至: {temp_file_path.name}")
        except Exception as e:
            if temporary_path.exists():
                temporary_path.unlink()
            logger.error(f"写入 {temp_file_path.name} 时发生严重错误: {e}")
            return  # 写入失败则直接阻断，绝对不能执行后续的归档操作
            
        self._archive()
        
        
if __name__ == "__main__":
    pass