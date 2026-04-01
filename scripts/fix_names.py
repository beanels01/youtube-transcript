#!/usr/bin/env python3
"""Fix proper nouns in all replicate transcript JSONs"""
import json, os, re

WORK_DIR = "/tmp/hearing_all"

# Whisper 誤辨 → 正確名稱
REPLACEMENTS = {
    # 京華城
    "進化城": "京華城", "精華城": "京華城", "金華城": "京華城",
    # 沈慶京
    "審刑金": "沈慶京", "審慶經": "沈慶京", "沈欣經": "沈慶京",
    "審慶晶": "沈慶京", "沈慶晶": "沈慶京", "審信經": "沈慶京",
    "陳欣欣": "沈慶京", "審信晶": "沈慶京", "沈欣晶": "沈慶京",
    "神清晶": "沈慶京", "神性金": "沈慶京", "審慶金": "沈慶京",
    "陳慶經": "沈慶京", "陳慶京": "沈慶京", "審刑晶": "沈慶京",
    "沈清晶": "沈慶京", "沈清京": "沈慶京", "審清晶": "沈慶京",
    "審清京": "沈慶京", "陳清京": "沈慶京", "陳清晶": "沈慶京",
    "審慶京": "沈慶京", "神慶京": "沈慶京", "神清京": "沈慶京",
    # 應曉薇
    "印曉薇": "應曉薇", "映曉威": "應曉薇", "映小威": "應曉薇",
    "英小微": "應曉薇", "印小微": "應曉薇", "印小薇": "應曉薇",
    "應小溫": "應曉薇", "應曉會": "應曉薇", "印曉微": "應曉薇",
    "映小微": "應曉薇", "映曉微": "應曉薇", "印曉為": "應曉薇",
    "映曉薇": "應曉薇", "英曉薇": "應曉薇", "英曉微": "應曉薇",
    "英小薇": "應曉薇",
    # 黃景茂
    "黃錦茂": "黃景茂", "黃錦帽": "黃景茂", "黃錦冒": "黃景茂",
    "黃金茂": "黃景茂", "黃金帽": "黃景茂",
    # 彭振聲
    "彭正森": "彭振聲", "彭震生": "彭振聲", "彭政生": "彭振聲",
    "彭聖": "彭振聲", "彭正生": "彭振聲", "彭振生": "彭振聲",
    "彭震森": "彭振聲", "彭正真": "彭振聲", "彭政森": "彭振聲",
    # 吳順民
    "吳順明": "吳順民", "無順名": "吳順民", "無稅民": "吳順民",
    "吳順名": "吳順民", "無順民": "吳順民", "吳稅民": "吳順民",
    # 張志澄
    "張志成": "張志澄", "張志誠": "張志澄", "張智成": "張志澄",
    "張智誠": "張志澄", "張志程": "張志澄",
    # 李文宗
    "李文中": "李文宗", "李文忠": "李文宗", "李文種": "李文宗",
    # 邵琇珮
    "邵秀沛": "邵琇珮", "邵修辈": "邵琇珮", "邵秀佩": "邵琇珮",
    "邵修沛": "邵琇珮", "邵修珮": "邵琇珮", "邵秀培": "邵琇珮",
    "邵琇沛": "邵琇珮", "邵秀蓓": "邵琇珮",
    # 常見法律術語修正
    "土利罪": "圖利罪", "收惠罪": "收賄罪",
    "貪污自罪": "貪污治罪", "貪汙制罪": "貪污治罪",
    "貪汙自罪": "貪污治罪",
    # 劉秀玲 (都委會執秘)
    "劉秀林": "劉秀玲", "劉秀玲": "劉秀玲",
}

# Build regex pattern (sort by length desc to match longer patterns first)
sorted_keys = sorted(REPLACEMENTS.keys(), key=len, reverse=True)
pattern = re.compile("|".join(re.escape(k) for k in sorted_keys))

def fix_text(text):
    return pattern.sub(lambda m: REPLACEMENTS[m.group()], text)

# Process all replicate JSONs
files = sorted([f for f in os.listdir(WORK_DIR) if f.endswith("_replicate.json")])
total_fixes = 0

for fname in files:
    fpath = os.path.join(WORK_DIR, fname)
    with open(fpath) as f:
        data = json.load(f)
    
    output = data.get("output", data)
    segments = output.get("segments", [])
    
    file_fixes = 0
    for seg in segments:
        old_text = seg.get("text", "")
        new_text = fix_text(old_text)
        if old_text != new_text:
            seg["text"] = new_text
            file_fixes += 1
    
    if file_fixes > 0:
        with open(fpath, "w") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"{fname}: {file_fixes} fixes")
        total_fixes += file_fixes
    else:
        print(f"{fname}: no fixes needed")

print(f"\nTotal: {total_fixes} fixes across {len(files)} files")
