import os
import sys
import requests
import json
import time
import urllib.parse
import re

# ================= 导入配置 =================
# 获取当前脚本所在目录 (scripts)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
# 向上推一级，获取项目根目录 (bawords)
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)

# 精准定位根目录下的 config.json
CONFIG_PATH = os.path.join(PROJECT_ROOT, 'config.json')

try:
    with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
        config = json.load(f)
except FileNotFoundError:
    print(f"[错误] 找不到配置文件: {CONFIG_PATH}")
    sys.exit(1)

EUDIC_TOKEN = config.get("EUDIC_TOKEN", "")
CATEGORY_ID = config.get("CATEGORY_ID", "0")

# 获取工作目录
WORKSPACE_DIR = config.get("WORKSPACE_DIR", PROJECT_ROOT)

# 将 temp.txt 文件的读取路径指向 output 目录
TEMP_FILE = os.path.join(WORKSPACE_DIR, "output", "temp.txt")
# ============================================

def push_words_and_notes():
    if not os.path.exists(TEMP_FILE):
        print(f"[系统] 未找到待推送文件: {TEMP_FILE}")
        return

    with open(TEMP_FILE, 'r', encoding='utf-8') as f:
        try:
            extracted_data = json.load(f)
        except json.JSONDecodeError:
            print("[错误] temp.txt 格式损坏，无法解析为 JSON。")
            return

    # 提取本次需要处理的单词列表
    words_to_process = list(extracted_data.keys())
    if not words_to_process:
        print("[系统] temp.txt 是空文件，无需推送。")
        os.remove(TEMP_FILE)
        return

    headers = {
        "Authorization": EUDIC_TOKEN,
        "User-Agent": "Mozilla/5.0",
        "Content-Type": "application/json"
    }

    # ================= 1. 批量推送生词 =================
    print(f"[系统] 准备向云端推送 {len(words_to_process)} 个生词")
    word_url = "https://api.frdic.com/api/open/v1/studylist/words"
    word_payload = {
        "language": "en",
        "id": CATEGORY_ID,
        "words": words_to_process
    }

    try:
        word_resp = requests.post(word_url, headers=headers, json=word_payload)
        if word_resp.status_code == 201:
            msg = word_resp.json().get("message", "无附加信息")
            print(f"[系统] 生词推送指令执行完毕: {msg}")
        else:
            print(f"[错误] 生词推送请求失败。状态码: {word_resp.status_code}")
            print(f"[错误] 报错信息: {word_resp.text}")
            return # 阻断后续操作，保留完整的 temp.txt 待重试
            
    except requests.exceptions.RequestException as e:
        print(f"[错误] 生词推送时网络异常: {e}")
        return

    # ================= 2. 遍历校验并推送例句(笔记) =================
    note_post_url = "https://api.frdic.com/api/open/v1/studylist/note"
    note_success_count = 0
    note_fail_count = 0
    note_skip_count = 0

    print("[系统] 开始校验并逐个推送单词例句(笔记)...")
    
    # 遍历键列表，以便我们在推送成功后可以从字典中安全地删除该键
    for word in words_to_process:
        new_note = extracted_data[word]
        
        # 如果这个词压根没有例句，直接标记为成功并从队列剔除
        if not new_note:
            del extracted_data[word]
            continue
            
        encoded_word = urllib.parse.quote(word)
        get_url = f"https://api.frdic.com/api/open/v1/studylist/note?language=en&word={encoded_word}"
        final_note = new_note
        
    # --- 查重阶段 ---
        try:
            get_resp = requests.get(get_url, headers=headers)
            if get_resp.status_code == 200:
                cloud_data = get_resp.json().get("data")
                if cloud_data:
                    cloud_note = cloud_data.get("note")
                    if cloud_note:
                        # 【核心修复】使用正则剥离欧路自带的 meta 标签，提取纯净历史笔记
                        clean_cloud_note = re.sub(r'<!--meta files.*?-->', '', cloud_note).strip()
                        
                        if new_note in clean_cloud_note:
                            print(f"  -> [跳过] '{word}' 例句已存在云端。")
                            note_skip_count += 1
                            del extracted_data[word] # 标记完成，移出队列
                            continue
                        
                        # 使用清洗后的纯净文本进行拼接
                        final_note = f"{clean_cloud_note}\n\n---\n\n{new_note}"
        except requests.exceptions.RequestException as e:
            print(f"[警告] 检查 '{word}' 历史笔记时网络异常，此次循环跳过该词，等待下一次重试。")
            note_fail_count += 1
            continue # 查重失败，保留在字典中等下次重试

        # --- 推送阶段 ---
        note_payload = {
            "language": "en",
            "word": word,
            "note": final_note
        }
        
        try:
            note_resp = requests.post(note_post_url, headers=headers, json=note_payload)
            if note_resp.status_code == 201:
                note_success_count += 1
                del extracted_data[word] # 推送成功，移出队列！
            else:
                note_fail_count += 1
                error_detail = note_resp.text.strip() if note_resp.text.strip() else "服务器空响应(可能被限流)"
                print(f"[警告] 单词 '{word}' 的笔记推送失败: {error_detail}")
                # 失败的单词会继续保留在 extracted_data 中
                
            # 增加稍长的延迟，应对欧路的并发限流风控
            time.sleep(3)
            
        except requests.exceptions.RequestException as e:
            print(f"[警告] 推送笔记 '{word}' 时网络崩溃: {e}")
            note_fail_count += 1

    # ================= 3. 收尾与断点续传机制 =================
    print(f"[系统] 笔记处理完毕：成功/跳过 {note_success_count + note_skip_count} 条，失败 {note_fail_count} 条。")
    
    if len(extracted_data) == 0:
        # 所有词（及笔记）都成功处理，删除临时文件
        os.remove(TEMP_FILE)
        print("[系统] 所有生词与笔记均已成功上云，临时文件 temp.txt 已安全删除，任务结束。")
    else:
        # 有失败的记录，将其覆写回 temp.txt
        with open(TEMP_FILE, 'w', encoding='utf-8') as f:
            json.dump(extracted_data, f, ensure_ascii=False, indent=4)
        print(f"[警告] 存在 {len(extracted_data)} 个推送失败的条目。")
        print("[系统] 失败条目已保存至 temp.txt，等待下一次运行重试。")

if __name__ == "__main__":
    push_words_and_notes()