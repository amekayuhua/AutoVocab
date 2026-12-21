import argparse

from config.settings import config
from utils.logger import logger
from core.spacycleaner import SpacyCleaner
from scripts.vocab_pusher import push_pending


def _create_cleaner(method: str):
    if method == "spacy":
        return SpacyCleaner()
    if method == "llm":
        from core.llmcleaner import LLMCleaner

        return LLMCleaner()
    raise ValueError(f"不支持的清洗引擎: {method}")


def run_daily_pipeline(cleaner_method: str | None = None, push_only: bool = False) -> int:
    """清洗当日笔记并推送；已有待办会优先续传。"""
    pending_file = config.output / "temp.txt"
    selected_method = (cleaner_method or config.clean_method).lower()
    try:
        if pending_file.exists():
            logger.info("发现上次遗留的待推送数据，先尝试续传。")
            pending_result = push_pending()
            if pending_result["status"] not in ("complete", "no_pending"):
                logger.error(
                    f"待办续传未完成，保留 {pending_result.get('pending', 0)} 个条目；"
                    "本次暂不处理 inbox 中的新笔记。"
                )
                return 1

        if push_only:
            logger.info("续传模式结束。")
            return 0

        logger.info(f"=== 开始每日流程 | 清洗引擎: {selected_method.upper()} ===")
        cleaner = _create_cleaner(selected_method)
        task_list = cleaner.txt_processor()
        if not task_list:
            logger.info("没有新的笔记需要清洗。")
            return 0

        result_list = cleaner.clean_words(task_list)
        if not result_list:
            logger.error("清洗没有产生结果；原始笔记仍留在 inbox 中。")
            return 1

        cleaner.aggregate(result_list)
        if not pending_file.exists():
            logger.error("未生成待推送文件；请检查清洗结果和 output 目录。")
            return 1

        push_result = push_pending()
        note_result = push_result.get("notes", {})
        word_list = push_result.get("word_list", [])
        if word_list:
            logger.info(f"当日推送生词清单: {', '.join(word_list)}")
        logger.info(
            "本次推送统计：词条 {words}，笔记成功 {success}，跳过 {skipped}，失败 {failed}，剩余 {pending}。".format(
                words=push_result.get("words", 0),
                success=note_result.get("success", 0),
                skipped=note_result.get("skipped", 0),
                failed=note_result.get("failed", 0),
                pending=push_result.get("pending", 0),
            )
        )
        return 0 if push_result["status"] == "complete" else 1
    except Exception as e:
        logger.error(f"流水线执行过程中发生未捕获的严重异常: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="清洗每日词汇笔记并同步到欧路词典")
    parser.add_argument(
        "--cleaner",
        choices=("spacy", "llm"),
        default=None,
        help="调试时覆盖 config/config.json 中的 clean_method；默认使用配置值",
    )
    parser.add_argument(
        "--push-only",
        action="store_true",
        help="只续传 output/temp.txt，不清洗 inbox 中的新笔记",
    )
    args = parser.parse_args()
    raise SystemExit(run_daily_pipeline(args.cleaner, args.push_only))