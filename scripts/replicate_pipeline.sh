#!/bin/bash
# Replicate whisper-diarization pipeline via curl
# 16 部京華城聽證會影片

REPLICATE_TOKEN="$REPLICATE_API_TOKEN"
WORK_DIR="/tmp/hearing_all"
OUTPUT_DIR="/Users/kii/.openclaw/workspace-research/聽證會逐字稿"
mkdir -p "$WORK_DIR" "$OUTPUT_DIR"

# Video list: id|label
VIDEOS=(
  "CXKiBIamLC4|01_1215上午"
  "0KeURwJSR_Q|02_1215下午"
  "9JyOZ5CWGz4|03_1216上午"
  "IB49wmaJWtw|04_1216下午"
  "NDpqyQ8TlV0|05_1217上午"
  "sO8SNz7mXis|06_1217下午"
  "X9M3axM1LIU|07_1218上午"
  "Q2uHOiwtENo|08_1218下午"
  "NfrdKX5NBQc|09_1219上午"
  "7SD1Ue5QAiE|10_1219下午"
  "DS56afN36A8|11_1222上午"
  "JaMUi1QUmbg|12_1222下午"
  "xV6hqj2Ybds|13_1223下午"
  "koSUntQfpmY|14_1224上午"
  "HXqeVOdrDrs|15_1224下午"
  "1NXVGenL8J8|16_0326宣判"
)

upload_to_replicate() {
  local file="$1"
  # Create upload URL
  local filename=$(basename "$file")
  local resp=$(curl -s -X POST "https://api.replicate.com/v1/files" \
    -H "Authorization: Bearer $REPLICATE_TOKEN" \
    -H "Content-Type: multipart/form-data" \
    -F "content=@${file}" \
    -F "filename=${filename}")
  
  local url=$(echo "$resp" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('urls',{}).get('get',''))" 2>/dev/null)
  if [ -z "$url" ]; then
    # Try alternate format
    url=$(echo "$resp" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('url',''))" 2>/dev/null)
  fi
  echo "$url"
}

run_prediction() {
  local file_url="$1"
  local vid="$2"
  
  # Create prediction
  local resp=$(curl -s -X POST "https://api.replicate.com/v1/predictions" \
    -H "Authorization: Bearer $REPLICATE_TOKEN" \
    -H "Content-Type: application/json" \
    -d "{
      \"version\": \"1495a9cddc83b2203b0d8d3516e38b80fd1572ebc4bc5700ac1da56a9b3ed886\",
      \"input\": {
        \"file\": \"${file_url}\",
        \"language\": \"zh\",
        \"prompt\": \"京華城案 聽證會 法庭 審判長 檢察官 辯護人 被告 柯文哲\"
      }
    }")
  
  local pred_id=$(echo "$resp" | python3 -c "import sys,json; print(json.load(sys.stdin).get('id',''))" 2>/dev/null)
  echo "$pred_id"
}

wait_prediction() {
  local pred_id="$1"
  local max_wait=3600  # 1 hour max
  local elapsed=0
  
  while [ $elapsed -lt $max_wait ]; do
    local resp=$(curl -s "https://api.replicate.com/v1/predictions/$pred_id" \
      -H "Authorization: Bearer $REPLICATE_TOKEN")
    
    local status=$(echo "$resp" | python3 -c "import sys,json; print(json.load(sys.stdin).get('status',''))" 2>/dev/null)
    
    if [ "$status" = "succeeded" ]; then
      echo "$resp"
      return 0
    elif [ "$status" = "failed" ] || [ "$status" = "canceled" ]; then
      echo "FAILED: $status"
      return 1
    fi
    
    sleep 15
    elapsed=$((elapsed + 15))
    echo -n "." >&2
  done
  echo "TIMEOUT"
  return 1
}

total=0
done_count=0

for entry in "${VIDEOS[@]}"; do
  IFS='|' read -r vid label <<< "$entry"
  total=$((total + 1))
  
  json_file="${WORK_DIR}/${vid}_replicate.json"
  
  if [ -f "$json_file" ]; then
    echo "[$total/16] $label — SKIP (json exists)"
    done_count=$((done_count + 1))
    continue
  fi
  
  echo ""
  echo "[$total/16] $label ($vid)"
  
  # Download mp3
  mp3_file="${WORK_DIR}/${vid}.mp3"
  if [ ! -f "$mp3_file" ]; then
    echo "  Downloading..."
    wav_file="${WORK_DIR}/${vid}.wav"
    if [ ! -f "$wav_file" ]; then
      yt-dlp -x --audio-format wav --audio-quality 0 -o "${WORK_DIR}/${vid}.%(ext)s" "https://www.youtube.com/watch?v=${vid}" 2>/dev/null
    fi
    ffmpeg -i "$wav_file" -ac 1 -ar 16000 -b:a 64k "$mp3_file" -y 2>/dev/null
    [ -f "$mp3_file" ] && rm -f "$wav_file"
  fi
  
  if [ ! -f "$mp3_file" ]; then
    echo "  ERROR: Download failed"
    continue
  fi
  
  size=$(du -h "$mp3_file" | cut -f1)
  echo "  File: $size"
  
  # Upload to Replicate
  echo "  Uploading..."
  file_url=$(upload_to_replicate "$mp3_file")
  
  if [ -z "$file_url" ]; then
    echo "  ERROR: Upload failed"
    continue
  fi
  echo "  Uploaded: $file_url"
  
  # Run prediction
  echo "  Starting prediction..."
  pred_id=$(run_prediction "$file_url" "$vid")
  
  if [ -z "$pred_id" ]; then
    echo "  ERROR: Prediction creation failed"
    continue
  fi
  echo "  Prediction: $pred_id"
  
  # Wait for completion
  echo -n "  Waiting"
  result=$(wait_prediction "$pred_id")
  echo ""
  
  if echo "$result" | grep -q "FAILED\|TIMEOUT"; then
    echo "  ERROR: $result"
    continue
  fi
  
  # Save result
  echo "$result" > "$json_file"
  echo "  Saved: $json_file"
  done_count=$((done_count + 1))
  
  echo "  [$done_count/16 complete]"
done

echo ""
echo "==============================="
echo "DONE! $done_count/16 completed"
echo "==============================="
