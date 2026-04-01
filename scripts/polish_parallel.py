#!/usr/bin/env python3
"""Parallel polish: 5 concurrent LLM calls per video"""
import json, os, re, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed

WORK_DIR = "/tmp/hearing_all"
OPENROUTER_KEY = os.environ.get("OPENROUTER_API_KEY", "$OPENROUTER_API_KEY")
NOTION_TOKEN = "$NOTION_API_KEY"
PARENT_PAGE_ID = "33415519-61bb-805e-8055-c036853c3d7e"
BATCH_SIZE = 25
PARALLEL = 20

with open("/Users/kii/.openclaw/workspace-research/speaker_mapping.json") as f:
    ALL_MAPPINGS = json.load(f)

PLAYLIST = [
    ("CXKiBIamLC4", "12/15 上午"), ("0KeURwJSR_Q", "12/15 下午"),
    ("9JyOZ5CWGz4", "12/16 上午"), ("IB49wmaJWtw", "12/16 下午"),
    ("NDpqyQ8TlV0", "12/17 上午"), ("sO8SNz7mXis", "12/17 下午"),
    ("X9M3axM1LIU", "12/18 上午"), ("Q2uHOiwtENo", "12/18 下午"),
    ("NfrdKX5NBQc", "12/19 上午"), ("7SD1Ue5QAiE", "12/19 下午"),
    ("DS56afN36A8", "12/22 上午"), ("JaMUi1QUmbg", "12/22 下午"),
    ("xV6hqj2Ybds", "12/23 下午"), ("koSUntQfpmY", "12/24 上午"),
    ("HXqeVOdrDrs", "12/24 下午"), ("1NXVGenL8J8", "3/26 宣判"),
]

SYSTEM_PROMPT = """你是法律逐字稿校對專家。潤飾法庭語音辨識逐字稿。

規則：
1. 修正錯字（如「假官」→「檢察官」、「何一婷」→「合議庭」、「甲灣」→「檢方」、「軍院」→「鈞院」、「編文人」→「辯護人」、「離阿局」→「都發局」、「圖管條例」→「都更條例」、「榮獎」→「容積獎勵」、「為老」→「危老」、「莫寮」→「幕僚」、「都計法」→「都市計畫法」）
2. 加標點符號
3. 人名用 **粗體**
4. 法律術語用正確寫法
5. 不改變原意、不刪段、不合併段落
6. 保留每行 [H:MM:SS] 說話者：格式，一行對一行

直接回傳，不加解釋。"""

ROLE_COLORS = {"審判長":"blue","檢察官":"red","被告":"purple","辯護人":"green","旁聽":"gray","不明":"gray"}

def get_color(t):
    for k,c in ROLE_COLORS.items():
        if k in t: return c
    return "default"

def llm(text):
    data = {"model":"qwen/qwen3.6-plus-preview:free","messages":[
        {"role":"system","content":SYSTEM_PROMPT},
        {"role":"user","content":f"潤飾以下逐字稿（保持行數一致）：\n\n{text}"}
    ],"temperature":0.3,"max_tokens":8000}
    for a in range(3):
        try:
            body = json.dumps(data).encode()
            req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions",data=body,method="POST")
            req.add_header("Authorization",f"Bearer {OPENROUTER_KEY}")
            req.add_header("Content-Type","application/json")
            with urllib.request.urlopen(req,timeout=120) as resp:
                return json.loads(resp.read())["choices"][0]["message"]["content"]
        except Exception as e:
            print(f"      err {a+1}: {e}"); time.sleep(3)
    return None

def polish_batch(batch_idx, raw_lines_batch):
    """Polish a single batch, return (batch_idx, polished_lines)"""
    text = "\n".join(raw_lines_batch)
    result = llm(text)
    if result:
        lines = [l.strip() for l in result.strip().split("\n") if l.strip()]
        return (batch_idx, lines)
    return (batch_idx, raw_lines_batch)  # fallback

def parse_bold(text):
    parts = re.split(r'(\*\*[^*]+\*\*)', text)
    rt = []
    for p in parts:
        if not p: continue
        if p.startswith('**') and p.endswith('**'):
            rt.append({"text":{"content":p[2:-2]},"annotations":{"bold":True}})
        else:
            rt.append({"text":{"content":p}})
    return rt if rt else [{"text":{"content":text}}]

def line_to_block(line):
    m = re.match(r'^(\[\d+:\d{2}:\d{2}\])\s*([^：]+)：(.+)$', line)
    if m:
        ts, spk, content = m.group(1), m.group(2), m.group(3)
        color = get_color(spk)
        rt = [{"text":{"content":f"{ts} {spk}："},"annotations":{"bold":True,"color":color}}]
        rt.extend(parse_bold(content))
        return {"object":"block","type":"paragraph","paragraph":{"rich_text":rt}}
    return {"object":"block","type":"paragraph","paragraph":{"rich_text":parse_bold(line[:2000])}}

def notion_req(method, path, data=None):
    url = f"https://api.notion.com/v1{path}"
    body = json.dumps(data).encode() if data else None
    req = urllib.request.Request(url,data=body,method=method)
    req.add_header("Authorization",f"Bearer {NOTION_TOKEN}")
    req.add_header("Notion-Version","2022-06-28")
    req.add_header("Content-Type","application/json")
    try:
        with urllib.request.urlopen(req) as resp: return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        print(f"  Notion {e.code}"); return None

def replace_notion_page(display, vid, polished_lines, summary):
    title = f"言詞辯論 {display}"
    # Find and archive old
    result = notion_req("GET", f"/blocks/{PARENT_PAGE_ID}/children?page_size=100")
    if result:
        for b in result.get("results",[]):
            if b.get("type")=="child_page" and b["child_page"]["title"]==title:
                notion_req("PATCH",f"/pages/{b['id']}",{"archived":True})
                time.sleep(0.3); break
    # Build blocks
    blocks = [
        {"object":"block","type":"callout","callout":{"icon":{"emoji":"📋"},
            "rich_text":[{"text":{"content":f"言詞辯論 {display}\n來源: https://www.youtube.com/watch?v={vid}\n✅ LLM 校對潤飾版"}}]}},
        {"object":"block","type":"callout","callout":{"icon":{"emoji":"📌"},
            "rich_text":[{"text":{"content":"重點摘要"},"annotations":{"bold":True}},{"text":{"content":f"\n\n{summary[:1800]}"}}]}},
        {"object":"block","type":"divider","divider":{}},
    ]
    for line in polished_lines:
        blocks.append(line_to_block(line))
    
    first, rest = blocks[:100], blocks[100:]
    r = notion_req("POST","/pages",{"parent":{"page_id":PARENT_PAGE_ID},"properties":{"title":[{"text":{"content":title}}]},"children":first})
    if r:
        pid = r["id"]
        for i in range(0,len(rest),100):
            b = rest[i:i+100]
            if b: notion_req("PATCH",f"/blocks/{pid}/children",{"children":b}); time.sleep(0.4)
        return pid
    return None

# ============ MAIN ============
print(f"=== Parallel Polish (x{PARALLEL}) ===\n")

for vid, display in PLAYLIST:
    polished_path = f"{WORK_DIR}/{vid}_polished_lines.json"
    if os.path.exists(polished_path):
        print(f"[{display}] SKIP")
        continue
    
    print(f"\n[{display}] ({vid})")
    
    with open(f"{WORK_DIR}/{vid}_replicate.json") as f:
        data = json.load(f)
    output = data.get("output", data)
    segments = output.get("segments", [])
    mapping = ALL_MAPPINGS.get(vid, {})
    
    raw_lines = []
    for seg in segments:
        spk = seg.get("speaker","UNKNOWN")
        name = mapping.get(spk, spk)
        start = seg.get("start",0)
        h,m,s = int(start//3600),int((start%3600)//60),int(start%60)
        text = seg.get("text","").strip()
        if text: raw_lines.append(f"[{h}:{m:02d}:{s:02d}] {name}：{text}")
    
    # Split into batches
    batches = []
    for i in range(0, len(raw_lines), BATCH_SIZE):
        batches.append((i // BATCH_SIZE, raw_lines[i:i+BATCH_SIZE]))
    
    total = len(batches)
    print(f"  {total} batches, {PARALLEL} parallel")
    
    # Run in parallel
    results = {}
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=PARALLEL) as executor:
        futures = {executor.submit(polish_batch, idx, batch): idx for idx, batch in batches}
        for future in as_completed(futures):
            idx, lines = future.result()
            results[idx] = lines
            print(f"    Batch {idx+1}/{total} done")
    
    # Reassemble in order
    polished = []
    for i in range(total):
        polished.extend(results.get(i, []))
    
    elapsed = time.time() - t0
    print(f"  {len(polished)} lines in {elapsed:.0f}s")
    
    # Save
    with open(polished_path, "w") as f:
        json.dump(polished, f, ensure_ascii=False, indent=2)
    
    # Load summary
    summ_path = f"{WORK_DIR}/{vid}_summary_clean.txt"
    summ = ""
    if os.path.exists(summ_path):
        with open(summ_path) as f: summ = f.read()
    else:
        summ = f"言詞辯論 {display}"
    
    # Upload to Notion
    print(f"  Uploading to Notion...")
    pid = replace_notion_page(display, vid, polished, summ)
    if pid:
        print(f"  OK ({len(polished)} lines)")
    else:
        print(f"  FAILED")
    time.sleep(0.5)

print("\n✅ ALL DONE!")
