# 🎙️ youtube-transcript

OpenClaw 技能：將 YouTube 影片自動轉錄為帶有說話者標註的精修逐字稿，並直接發布至 Notion。

> 下載 → 轉錄 → 辨識說話者 → 修正錯誤 → 摘要 → 發布

## 功能

- **播放清單支援** — 輸入播放清單網址，自動處理所有影片
- **說話者分離** — AI 辨識每段話由誰發言（透過 Replicate whisper-diarization）
- **LLM 校對潤飾** — 並行批次處理，修正語音辨識錯誤、補標點、人名粗體
- **中立摘要** — 自動生成每部影片的重點摘要，兩造並陳、不下結論
- **Notion 發布** — 按說話者角色標色、結構化索引頁面
- **中文優化** — 針對中文專有名詞（人名、法律術語）的校正對照表
- **可中斷恢復** — 每批次自動存檔，中斷後可從上次進度繼續

## 流程

```
YouTube 網址 / 播放清單
  ↓ yt-dlp + ffmpeg
音訊檔（MP3，單聲道 16kHz）
  ↓ Replicate（whisper-diarization）
原始逐字稿 + 說話者標籤
  ↓ 正則修正對照表
修正專有名詞
  ↓ LLM 潤飾（10-20 並行）
校對後逐字稿，人名 **粗體**、補標點
  ↓ LLM 摘要（中立、兩造並陳）
每場次重點摘要
  ↓ Notion API
發布頁面，說話者按角色標色
```

## 實際案例

本技能用於 **京華城案（113年度金訴字第51號）** 言詞辯論庭：
- 16 部法庭錄影
- 總計 42 小時音訊
- 完整逐字稿含說話者標註、校對潤飾、中立摘要

### 說話者顏色

| 角色 | 顏色 |
|------|------|
| 審判長 | 🔵 藍色 |
| 檢察官 | 🔴 紅色 |
| 辯護人 | 🟢 綠色 |
| 被告 | 🟣 紫色 |

## 費用估算

以 42 小時音訊（16 部影片）為例：

| 項目 | 費用 |
|------|------|
| Replicate 轉錄 + 說話者分離 | ~$10 |
| LLM 潤飾（Qwen 3.6 免費模型） | $0 |
| LLM 潤飾（Sonnet 付費模型） | ~$4 |
| Notion API | 免費 |
| **合計** | **$10–14** |

## 處理時間

| 步驟 | 時間 |
|------|------|
| 下載 16 部影片 | ~10 分鐘 |
| Replicate 轉錄 | ~90 分鐘 |
| LLM 潤飾（10 並行） | ~35 分鐘 |
| Notion 上傳 | ~15 分鐘 |
| **合計** | **約 2.5 小時** |

## 環境需求

- `yt-dlp` — YouTube 下載工具
- `ffmpeg` — 音訊轉檔
- [Replicate](https://replicate.com) API Token
- [OpenRouter](https://openrouter.ai) API Key（或任何 LLM 提供商）
- [Notion](https://www.notion.so/profile/integrations) Integration Token

## 快速開始

```bash
openclaw skills install youtube-transcript
```

設定環境變數：
```bash
export REPLICATE_API_TOKEN="r8_..."
export OPENROUTER_API_KEY="sk-or-..."
export NOTION_API_KEY="ntn_..."
```

對 Agent 說：
```
幫我轉錄這個 YouTube 播放清單並發布到 Notion：https://youtube.com/playlist?list=...
```

## 腳本說明

| 檔案 | 用途 |
|------|------|
| `scripts/replicate_pipeline.sh` | 下載音訊 + 送 Replicate 轉錄 |
| `scripts/fix_names.py` | 專有名詞正則校正 |
| `scripts/polish_parallel.py` | 並行 LLM 潤飾 + Notion 上傳 |
| `scripts/add_summaries_to_index.py` | 生成中立摘要 |
| `scripts/speaker_mapping_example.json` | 說話者 ID → 姓名對照範例 |

## 踩過的坑

- Whisper 對中文同音字辨識率不高（如「京華城」→「進化城」），必須建校正對照表
- 10 人以上場景的說話者分離準確度下降，建議人工抽查
- 免費 LLM（Qwen 3.6）對中文校對品質不輸付費模型
- Notion API 只能 append 不能 prepend，頁面結構要先規劃好
- 並行超過 20 會觸發 OpenRouter 429，10-15 並行是穩定甜蜜點
- 長時間任務用 `nohup` 避免 SSH 斷線導致中斷

## 授權

MIT
