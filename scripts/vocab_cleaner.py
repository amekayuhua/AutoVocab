import os
import shutil
import sys
import spacy
import json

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

# 获取工作目录
WORKSPACE_DIR = config.get("WORKSPACE_DIR", PROJECT_ROOT)

# 动态拼接各工作目录
INBOX_DIR = os.path.join(WORKSPACE_DIR, "inbox")
ARCHIVE_DIR = os.path.join(WORKSPACE_DIR, "archive")
OUTPUT_DIR = os.path.join(WORKSPACE_DIR, "output")

# 将 temp.txt 的生成路径指向 output 目录
TEMP_FILE = os.path.join(OUTPUT_DIR, "temp.txt")

# 确保 output 目录存在，防止写入时报错
os.makedirs(OUTPUT_DIR, exist_ok=True)
# ============================================

try:
    print("[系统] 正在加载 spaCy 英文 NLP 模型，请稍候...")
    nlp = spacy.load("en_core_web_sm")
except OSError:
    print("[错误] 未找到 spaCy 的 en_core_web_sm 模型。")
    sys.exit(1)

def get_prototype(text):
    """保持原有的基础清洗逻辑，仅豁免代词"""
    doc = nlp(text)
    lemmas = []
    
    for token in doc:
        if token.pos_ == "PRON":
            lemmas.append(token.text.lower())
        else:
            lemmas.append(token.lemma_.lower())
            
    return " ".join(lemmas)

def process_directory():
    if not os.path.exists(INBOX_DIR):
        print(f"[错误] 找不到指定的收件箱目录: {INBOX_DIR}")
        return
        
    files_to_process = [f for f in os.listdir(INBOX_DIR) 
                        if f.endswith('.txt') and f.lower() != 'temp.txt']
    
    if not files_to_process:
        print(f"[系统] {INBOX_DIR} 目录下没有需要处理的新文件。")
        return
        
    # 用于存储 { "单词原型": "例句" } 的字典
    extracted_data = {}
    
    print(f"[系统] 开始处理 {INBOX_DIR} 目录下的 {len(files_to_process)} 个文件...")
    
    for filename in files_to_process:
        file_path = os.path.join(INBOX_DIR, filename)
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            
        current_words_raw = []
        current_example_lines = []

        def save_current_block():
            if not current_words_raw:
                return
                
            # 【重要修改】使用换行符 \n 拼接多行例句，保留中英对照的换行格式
            example_text = "\n".join(current_example_lines).strip()
            
            for cw in current_words_raw:
                prototype_word = get_prototype(cw)
                
                if prototype_word not in extracted_data:
                    extracted_data[prototype_word] = example_text
                else:
                    existing_example = extracted_data[prototype_word]
                    if example_text and example_text not in existing_example:
                        if existing_example:
                            # 【重要修改】同一单词出现多次时，使用分隔线拉开距离
                            extracted_data[prototype_word] = existing_example + "\n\n---\n\n" + example_text
                        else:
                            extracted_data[prototype_word] = example_text

        for line in lines:
            line = line.strip()
            if not line:
                save_current_block()
                current_words_raw = []
                current_example_lines = []
            else:
                if not current_words_raw:
                    raw_words = line.replace('，', ',').split(',')
                    current_words_raw = [w.strip() for w in raw_words if w.strip()]
                else:
                    current_example_lines.append(line)
                    
        save_current_block()
            
    # 将字典保存为 JSON 格式
    with open(TEMP_FILE, 'w', encoding='utf-8') as f:
        json.dump(extracted_data, f, ensure_ascii=False, indent=4)
            
    print(f"[系统] 提取完成！共提取 {len(extracted_data)} 个独立原型。")
    print(f"[系统] 汇总结果已保存至: {TEMP_FILE}")
    
    os.makedirs(ARCHIVE_DIR, exist_ok=True)
    for filename in files_to_process:
        src_path = os.path.join(INBOX_DIR, filename)
        dst_path = os.path.join(ARCHIVE_DIR, filename)
        
        if os.path.exists(dst_path):
            os.remove(dst_path)
        shutil.move(src_path, dst_path)
        print(f"[系统] 原文件已归档: {filename} -> archive目录")

if __name__ == "__main__":
    process_directory()