# YouTube Shorts Pipeline

A Telegram-controlled pipeline that turns a topic into a captioned vertical video, with human approval at each step.

## Problem
Producing short explainer videos by hand (script, voice, visuals, captions, editing) is slow.

## Workflow
```mermaid
flowchart LR
S[n8n schedule] --> T[Telegram: start?] --> G[Gemini script] --> A{Approve script}
A --> I[Images: Cloudflare FLUX or sent by you] --> B{Approve images}
B --> R[Render: Kokoro voice, captions, FFmpeg] --> V{Approve video}
V --> L[Saved and logged]
```

## Features
- Script drafting, with edit or regenerate from your phone
- Generated or manually sent images; redo or replace any one
- AI voiceover, camera movement, crossfades, word-highlight captions
- Only your Telegram chat ID can control the bot
- Decisions logged to `outputs/log.csv`

## Stack
n8n (self-hosted), Python, Gemini API, Cloudflare Workers AI, Telegram Bot API, Kokoro TTS, Pillow, FFmpeg.

## Setup (Windows)
1. Install Node.js 24, Python 3.12 and FFmpeg.
2. Copy this repository to `C:/youtube`.
3. `py -3.12 -m pip install kokoro-onnx soundfile pillow numpy requests`
4. Copy `config.example.json` to `config.json` and fill it in. Never commit it.
5. `py -3.12 bot.py chatid` prints your chat ID.
6. Test with `py -3.12 bot.py`.
7. PowerShell: `$env:NODES_EXCLUDE="[]"; n8n start`. Import `video_bot.json` and publish.

## Configuration
`telegram_token`, `chat_id`, `gemini_key`, and optionally `cloudflare_account_id` and `cloudflare_token`. `NODES_EXCLUDE="[]"` enables the Execute Command node; keep n8n on localhost.

## Test results
- Full bot flow (start, script, images, redo, video, approval) passed on Linux against **mock** Telegram, Gemini and Cloudflare services.
- The earlier form workflow (`workflow.json`) was tested in n8n on Linux and has rendered a video on Windows.
- Not yet tested: the bot with the real services, or the schedule over time.

## Demo
Not yet uploaded.

## Limitations
- The laptop must be on and running n8n.
- No automatic posting or analytics.
- Caption timing is estimated.
- AI scripts and medical images can be wrong; check every one.
- Educational content, not medical advice.

## Next
Real-service test, demo video, better illustrations.

## Development notes
Built with AI assistance. Developed first inside `ai-automation-portfolio`, where the earlier commit history remains.
