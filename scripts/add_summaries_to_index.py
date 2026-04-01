#!/usr/bin/env python3
"""Generate summaries for all 16 videos and add to index page"""
import json, os, time, urllib.request, urllib.error

NOTION_TOKEN = "$NOTION_API_KEY"
PARENT_PAGE_ID = "33415519-61bb-805e-8055-c036853c3d7e"
WORK_DIR = "/tmp/hearing_all"
OPENROUTER_KEY = os.environ.get("OPENROUTER_API_KEY", "$OPENROUTER_API_KEY")

with open("/Users/kii/.openclaw/workspace-research/speaker_mapping.json") as f:
    ALL_MAPPINGS = json.load(f)

PLAYLIST = [
    ("CXKiBIamLC4", "12/15 上午"),
    ("0KeURwJSR_Q", "12/15 下午"),
    ("9JyOZ5CWGz4", "12/16 上午"),
    ("IB49wmaJWtw", "12/16 下午"),
    ("NDpqyQ8TlV0", "12/17 上午"),
    ("sO8SNz7mXis", "12/17 下午"),
    ("X9M3axM1LIU", "12/18 上午"),
    ("Q2uHOiwtENo", "12/18 下午"),
    ("NfrdKX5NBQc", "12/19 上午"),
    ("7SD1Ue5QAiE", "12/19 下午"),
    ("DS56afN36A8", "12/22 上午"),
    ("JaMUi1QUmbg", "12/22 下午"),
    ("xV6hqj2Ybds", "12/23 下午"),
    ("koSUntQfpmY", "12/24 上午"),
    ("HXqeVOdrDrs", "12/24 下午"),
    ("1NXVGenL8J8", "3/26 宣判"),
]

def notion_req(method, path, data=None):
    url = f"https://api.notion.com/v1{path}"
    body = json.dumps(data).encode() if data else None
    req = urllib.request.Request(url, data=body, method=method)
    req.add_header("Authorization", f"Bearer {NOTION_TOKEN}")
    req.add_header("Notion-Version", "2022-06-28")
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req) as resp: return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        print(f"  Notion {e.code}"); return None

def generate_summary(vid, display):
    cache = f"{WORK_DIR}/{vid}_summary_clean.txt"
    if os.path.exists(cache):
        with open(cache) as f: return f.read()
    
    # Load transcript
    fpath = f"{WORK_DIR}/{vid}_replicate.json"
    with open(fpath) as f:
        data = json.load(f)
    output = data.get("output", data)
    segments = output.get("segments", [])
    mapping = ALL_MAPPINGS.get(vid, {})
    
    # Build sample text
    lines = []
    for seg in segments[:50]:
        spk = seg.get("speaker","?")
        name = mapping.get(spk, spk)
        text = seg.get("text","").strip()
        if text: lines.append(f"{name}：{text}")
    sample = "\n".join(lines)
    
    data = {"model":"qwen/qwen3.6-plus-preview:free","messages":[
        {"role":"system","content":"你是法律逐字稿摘要專家。必須嚴格中立，兩造並陳，不做事實認定，不下結論。用繁體中文。不要用markdown語法。"},
        {"role":"user","content":f"""京華城案（113年度金訴字第51號）言詞辯論 {display}。

根據以下逐字稿片段，生成中立摘要（150-200字），格式：

本場次由[誰]進行[論告/答辯]。
檢方主張：[用「檢方主張」「檢方認為」開頭]
辯方主張：[用「辯方主張」「辯方認為」開頭]
爭點：[雙方就哪些事實有不同認定]
涉及被告：[人名]

規則：不使用「不法利益」等結論性詞語，改用「檢方所指稱的利益」；爭議事實用「雙方就...有不同認定」。

逐字稿片段：
{sample[:4000]}"""}
    ],"temperature":0.3,"max_tokens":300}
    
    try:
        body = json.dumps(data).encode()
        req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions",data=body,method="POST")
        req.add_header("Authorization",f"Bearer {OPENROUTER_KEY}")
        req.add_header("Content-Type","application/json")
        with urllib.request.urlopen(req,timeout=60) as resp:
            result = json.loads(resp.read())["choices"][0]["message"]["content"]
            with open(cache, "w") as f: f.write(result)
            return result
    except Exception as e:
        print(f"  Error: {e}")
        return f"言詞辯論 {display}"

# ============ MAIN ============
print("Generating summaries for all 16 videos...\n")

# Build all summaries
all_blocks = [
    {"object":"block","type":"heading_2","heading_2":{"rich_text":[{"text":{"content":"各場次重點摘要"}}]}},
]

for vid, display in PLAYLIST:
    print(f"  {display}...", end=" ", flush=True)
    summ = generate_summary(vid, display)
    print(f"OK ({len(summ)} chars)")
    
    all_blocks.append({"object":"block","type":"callout","callout":{
        "icon":{"emoji":"📅"},
        "rich_text":[
            {"text":{"content":f"{display}\n"},"annotations":{"bold":True,"color":"blue"}},
            {"text":{"content":summ[:1800]}}
        ]
    }})
    time.sleep(2)  # Rate limit for free model

# Add divider after summaries
all_blocks.append({"object":"block","type":"divider","divider":{}})

# Append to index page
print(f"\nAdding {len(all_blocks)} blocks to index page...")
# Notion max 100 blocks per append
for i in range(0, len(all_blocks), 100):
    batch = all_blocks[i:i+100]
    notion_req("PATCH", f"/blocks/{PARENT_PAGE_ID}/children", {"children": batch})
    time.sleep(0.5)

print("✅ Done!")
