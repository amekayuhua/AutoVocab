from config.settings import config
from utils.logger import logger


import os
import json
import time
import re
from concurrent.futures import ThreadPoolExecutor, as_completed

from core.eudic_client import EudicAPIError, EudicClient

# ================= 导入配置 =================
EUDIC_TOKEN = config.eudic_token
CATEGORY_ID = config.category_id
TEMP_FILE = config.output / "temp.txt"
NOTE_MAX_WORKERS = 1
MIN_REQUEST_INTERVAL = 2.5
eudic_client = EudicClient(
    EUDIC_TOKEN,
    CATEGORY_ID,
    proxy_url=config.eudic_proxy,
    min_request_interval=MIN_REQUEST_INTERVAL,
)
# ============================================

def _process_temp() -> dict | None:
    if not os.path.exists(TEMP_FILE):
        logger.info("没有需要推送的词句缓存文件。")
        return None

    with open(TEMP_FILE, 'r', encoding='utf-8') as f:
        try:
            extracted_data: dict = json.load(f)
        except json.JSONDecodeError:
            raise ValueError("temp.txt 格式损坏，无法解析为 JSON。")
    if not isinstance(extracted_data, dict):
        raise ValueError("temp.txt 内容必须是单词到笔记的 JSON 对象。")
    return extracted_data
    
def push_words(data: dict) -> bool:
    
    extracted_data = data

    words_to_process = list(extracted_data.keys())
    if not words_to_process:
        logger.info("temp.txt 是空文件，无需推送。")
        if os.path.exists(TEMP_FILE):
            os.remove(TEMP_FILE)
        return True

    # ================= 1. 批量推送生词 =================
    logger.info(f"准备向云端推送 {len(words_to_process)} 个生词")
    try:
        msg = eudic_client.push_words(words_to_process)
        logger.info(f"生词推送指令执行完毕: {msg or '成功'}")
        return True
    except EudicAPIError as e:
        logger.error(f"生词推送时网络异常: {e}")
        return False

def _push_single_note(word: str, note: str) -> dict:
    """查询并推送一个单词的笔记，返回结果给主线程。"""
    if not note:
        return {"word": word, "status": "skipped"}

    final_note = note

    try:
        cloud_note = eudic_client.get_note(word)
        if cloud_note:
            clean_cloud_note = re.sub(
                r'<!--meta files.*?-->', '', cloud_note
            ).strip()
            if note in clean_cloud_note:
                logger.info(f"'{word}' 例句已存在云端。")
                return {"word": word, "status": "skipped"}
            final_note = f"{clean_cloud_note}\n\n---\n\n{note}"

        eudic_client.push_note(word, final_note)
        return {"word": word, "status": "success"}
    except EudicAPIError as e:
        return {"word": word, "status": "failed", "error": str(e)}


def _save_pending(data: dict) -> None:
    """把尚未完成的条目写回 temp.txt，支持中断后续传。"""
    temporary_path = TEMP_FILE.with_name(f"{TEMP_FILE.name}.tmp")
    with open(temporary_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=4)
    os.replace(temporary_path, TEMP_FILE)


def push_notes(data: dict) -> dict:
    """并发处理笔记，并在每个任务完成后保存断点。"""
    if not data:
        if os.path.exists(TEMP_FILE):
            os.remove(TEMP_FILE)
        return {"success": 0, "skipped": 0, "failed": 0}

    success_count = 0
    skipped_count = 0
    failed_count = 0

    with ThreadPoolExecutor(max_workers=NOTE_MAX_WORKERS) as executor:
        future_to_word = {
            executor.submit(_push_single_note, word, note): word
            for word, note in list(data.items())
        }

        for future in as_completed(future_to_word):
            word = future_to_word[future]
            try:
                result = future.result()
            except Exception as e:
                result = {"word": word, "status": "failed", "error": str(e)}

            if result["status"] == "success":
                success_count += 1
                del data[word]
            elif result["status"] == "skipped":
                skipped_count += 1
                del data[word]
            else:
                failed_count += 1
                logger.error(
                    f"单词 '{word}' 的笔记处理失败: {result.get('error', '未知错误')}"
                )

            # 每完成一个任务就保存，避免批次中断时丢失已完成进度。
            if data:
                _save_pending(data)
            elif os.path.exists(TEMP_FILE):
                os.remove(TEMP_FILE)

    logger.info(
        f"笔记处理完成：成功 {success_count} 条，跳过 {skipped_count} 条，失败 {failed_count} 条。"
    )
    if data:
        logger.warning(f"仍有 {len(data)} 个条目保留在 temp.txt，等待下次重试。")

    return {
        "success": success_count,
        "skipped": skipped_count,
        "failed": failed_count,
    }


def push_pending() -> dict:
    """读取待办文件，推送生词与笔记并返回可供入口汇报的状态。"""
    try:
        data = _process_temp()
    except (OSError, ValueError) as error:
        logger.error(f"无法读取待推送文件: {error}")
        return {"status": "failed", "error": str(error), "pending": 0}

    if data is None:
        return {"status": "no_pending", "words": 0, "pending": 0}

    word_count = len(data)
    if not data:
        os.remove(TEMP_FILE)
        return {"status": "complete", "words": 0, "pending": 0}

    words_to_process = list(data.keys())
    if not push_words(data):
        return {
            "status": "failed",
            "words": word_count,
            "word_list": words_to_process,
            "pending": word_count,
        }

    note_results = push_notes(data)
    return {
        "status": "complete" if not data else "partial",
        "words": word_count,
        "word_list": words_to_process,
        "notes": note_results,
        "pending": len(data),
    }


if __name__ == "__main__":
    result = push_pending()
    raise SystemExit(0 if result["status"] in ("complete", "no_pending") else 1)