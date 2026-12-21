# AutoVocab (BAwords)

将每日英文笔记清洗为词形原型，并自动将生词与例句笔记同步到欧路词典（Eudic）生词本。

## 功能特点

- **双清洗引擎**：支持本地 `spaCy`（`en_core_web_sm`）与兼容 OpenAI 接口的 `LLM` 清洗器；LLM 失败比例达到 50% 时自动降级至 `spaCy`。
- **云端查重与并发同步**：批量添加生词，并多线程比对与追加例句笔记，跳过已存在的相同内容。
- **断点续传与归档**：清洗结果先写入 `output/temp.txt` 并归档原始笔记至 `archive/`；推送失败条目留在 `temp.txt`，下次运行优先续传。
- **代理显式配置**：支持通过 `eudic_proxy` 指定 HTTP/HTTPS 代理，隔离环境变量干扰，适配 Windows / WSL 混合环境。

## 目录结构

```text
.
├── config/
│   ├── config.example.json   # 配置模板
│   ├── settings.py           # 配置加载
│   └── system_prompt.txt     # LLM 清洗系统提示词
├── core/
│   ├── base.py               # 抽象基类（解析、聚合、归档）
│   ├── spacycleaner.py       # spaCy 本地词形还原
│   ├── llmcleaner.py         # LLM 词形还原与自动降级
│   └── eudic_client.py       # 欧路词典 API 客户端
├── scripts/
│   ├── vocab_pusher.py       # 推送与续传逻辑
│   └── retry_orchestrator.sh # Bash 有限重试脚本（含 403 熔断）
├── utils/                    # 日志与辅助工具
├── inbox/                    # 待处理笔记目录
├── output/                   # 临时队列与输出目录
├── archive/                  # 已处理笔记归档
└── main.py                   # 统一运行入口
```

## 快速开始

1. **安装依赖**（建议 Python 3.12+）：

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

   如需使用 LLM 清洗引擎，请额外安装 `openai` 包（当前 `requirements.txt` 尚未收录）。

2. **配置凭据**：

   复制 `config/config.example.json` 为 `config/config.json`，填入欧路词典 `eudic_token`、`category_id`、`category_name`，并按需选择 `clean_method`（`spacy` 或 `llm`）及 `eudic_proxy`（不需要代理时设为 `null`）。

   > 请勿将真实凭据提交到版本库。

## 每日使用

1. 将 `.txt` 笔记放入 `inbox/`。每个区块第一行写单词（多个单词用英文或中文逗号分隔），后续行写例句和翻译，区块之间空一行。
2. 在项目根目录运行：

   ```powershell
   .\.venv\Scripts\python.exe main.py
   ```

### 常用选项

- **仅续传遗留队列**（不处理 `inbox/` 新笔记）：

  ```powershell
  .\.venv\Scripts\python.exe main.py --push-only
  ```

- **临时切换清洗引擎**（仅覆盖本次运行，不修改配置）：

  ```powershell
  .\.venv\Scripts\python.exe main.py --cleaner spacy
  .\.venv\Scripts\python.exe main.py --cleaner llm
  ```

## 说明

- 若 `output/temp.txt` 仍有未完成条目，再次运行 `main.py` 会优先续传；续传未完成前不会处理新笔记。
- 原始笔记在待推送数据成功写入 `output/temp.txt` 后移入 `archive/`。
- `scripts/vocab_pusher.py` 为推送组件入口；`scripts/vocab_cleaner.py` 与 `scripts/word_pusher.py` 为历史脚本，日常请使用根目录的 `main.py`。
