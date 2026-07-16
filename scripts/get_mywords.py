import requests
import csv
import os
import re
import json

import os
import sys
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

EUDIC_TOKEN = config.get("EUDIC_TOKEN")
CATEGORY_ID = config.get("CATEGORY_ID")          
CATEGORY_NAME = config.get("CATEGORY_NAME")  

# 获取工作目录
WORKSPACE_DIR = config.get("WORKSPACE_DIR", PROJECT_ROOT)

# 将导出的 CSV 数据直接指向 output 目录
SAVE_DIR = os.path.join(WORKSPACE_DIR, "output")

# 确保 output 目录存在，防止写入时报错
os.makedirs(SAVE_DIR, exist_ok=True)
# ============================================

def clean_and_split_exp(raw_exp):
    """清洗 HTML 标签，并将核心释义与扩展属性分离"""
    if not raw_exp:
        return "", ""
        
    parts = re.split(r'<br\s*/?>', raw_exp, flags=re.IGNORECASE)
    main_exp = []
    extensions = []
    
    ext_pattern = re.compile(r'^[\u4e00-\u9fa5\s]{2,8}[:：]')
    
    for part in parts:
        clean_part = re.sub(r'<[^>]+>', '', part)
        clean_part = re.sub(r'\s+', ' ', clean_part).strip()
        
        if not clean_part:
            continue
            
        if ext_pattern.match(clean_part):
            extensions.append(clean_part)
        else:
            main_exp.append(clean_part)
            
    return " ".join(main_exp), " | ".join(extensions)

def fetch_and_export_words():
    os.makedirs(SAVE_DIR, exist_ok=True)
    file_path = os.path.join(SAVE_DIR, f"{CATEGORY_NAME}.csv")
    
    with open(file_path, mode='w', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['word', 'exp', 'extension', 'star', 'add_time'])
        
        page = 0
        total_fetched = 0
        page_size = 100
        
        print(f"[系统] 开始获取生词本 '{CATEGORY_NAME}' 的单词数据...")
        
        while True:
            # 严格使用 id 参数以避免路由去法语词库
            url = f"https://api.frdic.com/api/open/v1/studylist/words?language=en&id={CATEGORY_ID}&page={page}&page_size={page_size}"
            
            headers = {
                "Authorization": EUDIC_TOKEN,
                "User-Agent": "Mozilla/5.0"
            }
            
            try:
                response = requests.get(url, headers=headers)
                
                if response.status_code != 200:
                    print(f"[错误] 请求被服务器拒绝。发生于抓取第 {page} 页时。")
                    print(f"[错误] HTTP 状态码: {response.status_code}")
                    print(f"[错误] 接口原始返回信息: {response.text}")
                    print(f"[诊断] 抓取流程已安全中断。")
                    break
                    
                data = response.json().get("data", [])
                
                if not data:
                    print("[系统] 当前页未返回数据，抓取结束。")
                    break
                    
                for item in data:
                    word = item.get('word', '')
                    raw_exp = item.get('exp', '')
                    star = item.get('star', 0)
                    add_time = item.get('add_time', '')
                    
                    # 取消外部调用，直接进行正则清洗和拆分
                    exp, extension = clean_and_split_exp(raw_exp)
                            
                    writer.writerow([word, exp, extension, star, add_time])
                    total_fetched += 1
                    
                print(f"[系统] 成功抓取第 {page} 页，当前页提取 {len(data)} 个单词，已累计处理 {total_fetched} 个单词。")
                
                # 提前中止逻辑，防止 400 越界报错
                if len(data) < page_size:
                    print("[系统] 已触及生词本数据末尾，自动停止分页请求。")
                    break

                page += 1
                
                if page > 50:
                    print("[系统] 触发安全限制：已达到最大分页数(50页)，强制停止。")
                    break
                    
            except requests.exceptions.RequestException as e:
                print(f"[错误] 网络层级崩溃或连接超时，详细原因: {e}")
                break
                
        print("\n----------------------------------------")
        print(f"[结果] 数据导出完毕！共成功提取 {total_fetched} 个单词。")
        print(f"[结果] 文件保存路径: {file_path}")
        print("----------------------------------------")

if __name__ == "__main__":
    fetch_and_export_words()