# AutoVocab

面向 AI Agent 自动化调度的每日生词笔记清洗与欧路词典（Eudic）云端同步工具。

通过统一入口 `main.py` 将 `inbox/` 中的原始英文笔记清洗为词形原型，经云端查重后同步生词与例句至欧路词典生词本，并内置断点续传、自动降级、403 熔断重试与可选 Telegram 通知，适合交给 cron 或 AI Agent 无人值守执行。

## 核心特性

- **Agent / Cron 友好**：统一入口 `main.py`，以退出码（`0` 完成或无新任务，非零需续传/排查）区分状态；不带参数时严格遵从 `config/config.json`。
- **双清洗引擎与自动降级**：支持本地 `spaCy`（`en_core_web_sm`）与兼容 OpenAI 接口的 `LLM` 清洗器；LLM 失败比例达到 50% 时自动降级为 `spaCy` 处理整批任务。
- **云端查重与并发同步**：批量添加生词，多线程比对并追加例句笔记，跳过云端已存在的相同内容。
- **断点续传与安全归档**：清洗结果写入 `output/temp.txt` 后才将原笔记归档至 `archive/`；推送失败条目留在 `temp.txt`，下次调度优先续传，未完成前不消费新笔记。
- **有限重试与熔断**：配套 `scripts/retry_orchestrator.sh`，在 WSL / Git Bash 下按 10 秒间隔最多重试 10 轮 `--push-only`，检测到 `403` 立即熔断。
- **混合环境代理隔离**：通过 `eudic_proxy` 显式配置 HTTP/HTTPS 代理，禁用隐式环境变量继承，适配 WSL 调度 Windows Python 的场景。
- **可选结果通知**：提供 `scripts/notify_telegram.py`，配合 `telegram` 配置推送运行摘要。

## 目录结构

```text
.
├── config/
│   ├── config.example.json   # 配置模板
│   ├── settings.py           # Pydantic 配置加载
│   └── system_prompt.txt     # LLM 清洗系统提示词
├── core/
│   ├── base.py               # 抽象基类（解析、聚合、归档）
│   ├── spacycleaner.py       # spaCy 本地词形还原
│   ├── llmcleaner.py         # LLM 词形还原与自动降级
│   └── eudic_client.py       # 欧路词典 API 客户端（限速、重试、代理）
├── scripts/
│   ├── vocab_pusher.py       # 推送与续传核心逻辑
│   ├── retry_orchestrator.sh # Bash 有限重试脚本（含 403 熔断）
│   └── notify_telegram.py    # 可选 Telegram 通知脚本
├── utils/                    # 日志与辅助工具
├── inbox/                    # 待处理笔记目录
├── output/                   # 临时队列 temp.txt 与导出输出
├── archive/                  # 已处理笔记归档
└── main.py                   # 统一调度入口
```

## 快速开始

1. **安装依赖**（建议 Python 3.12+）：

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

2. **配置凭据**：

   复制 `config/config.example.json` 为 `config/config.json`，按需填写：
   - 欧路词典：`eudic_token`、`category_id`、`category_name`
   - 清洗策略：`clean_method`（`spacy` 或 `llm`）及 `llm_config`
   - 网络代理：`eudic_proxy`（不需要代理时设为 `null`）
   - 通知（可选）：`telegram`

   > 请勿将真实凭据提交到版本库，也不要在 Agent 日志或通知中输出 Token。

## 自动化调度与常用命令

### 输入格式

将 `.txt` 笔记放入 `inbox/`。每个区块第一行写单词（多个单词用英文或中文逗号分隔），后续行写例句和翻译，区块之间空一行。

### 调度命令

- **标准每日流程**（Agent / cron 默认调用）：

  ```powershell
  .\.venv\Scripts\python.exe main.py
  ```

  WSL / Bash 调起 Windows 虚拟环境：

  ```bash
  ./.venv/Scripts/python.exe main.py
  ```

- **仅续传遗留队列**（不消费 `inbox/` 新笔记）：

  ```powershell
  .\.venv\Scripts\python.exe main.py --push-only
  ```

- **非 403 推送失败后的有限重试**（WSL / Git Bash）：

  ```bash
  bash scripts/retry_orchestrator.sh
  ```

- **临时切换清洗引擎**（仅用于人工调试或对比，不修改配置文件）：

  ```powershell
  .\.venv\Scripts\python.exe main.py --cleaner spacy
  .\.venv\Scripts\python.exe main.py --cleaner llm
  ```

- **发送结果通知**（可选）：

  ```powershell
  .\.venv\Scripts\python.exe scripts/notify_telegram.py "AutoVocab sync completed"
  ```

## 调度注意事项

- **空跑与完成**：无 `output/temp.txt` 且 `inbox/` 无 `.txt` 时返回 `0`（无新任务）；推送全部完成时删除 `output/temp.txt` 并返回 `0`。
- **失败保护**：本地配置错误、`temp.txt` JSON 损坏或 HTTP `403` 时应立即停止重试并保留现场，等待人工排查。
- **状态隔离**：续传未完成前，新笔记始终保留在 `inbox/`，不会被提前清洗或归档。
