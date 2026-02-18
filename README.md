# TpT Auto-Generator 🎯

Automated worksheet creation for Teachers Pay Teachers using Gemini Web (FREE!)

## How It Works

```
┌─────────────────────────────────────────────────────┐
│  EXTENSION UI → PYTHON SERVER → TpT AUTOMATION     │
│                                                     │
│  1. Click "Start" in Chrome Extension              │
│  2. Server searches TpT automatically               │
│  3. Shows 5 best products to select                │
│  4. Click "Generate" → Gemini creates worksheet    │
│  5. Click "Upload" → Posts to TpT automatically    │
│  6. Repeat!                                         │
└─────────────────────────────────────────────────────┘
```

## Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
playwright install chromium
```

### 2. Start the Server
```bash
run_server.bat
```
Keep this window open! The extension connects to this server.

### 3. Load Chrome Extension
1. Open Chrome → `chrome://extensions`
2. Enable "Developer mode"
3. Click "Load unpacked"
4. Select folder: `extension`
5. Pin the extension

### 4. Start Automation
1. Click the extension icon
2. Click **"Start Automation"**
3. Select a product from the list
4. Click **"Generate"** → waits for Gemini
5. Click **"Upload"** → posts to TpT

## Features

✅ Auto-search TpT for trending products  
✅ Analyze product patterns automatically  
✅ Generate similar worksheets using Gemini Web (FREE!)  
✅ Create PDF and Word files  
✅ Auto-upload to TpT with AI disclosure checked  
✅ Configurable wait times and daily limits  

## Project Structure

```
tpt-auto-generator/
├── server.py              # HTTP Server (extension communication)
├── main.py               # CLI runner
├── config.yaml           # Configuration
├── requirements.txt      # Dependencies
├── run_server.bat        # Start server
├── install.bat          # Setup script
│
├── backend/
│   ├── scraper.py        # TpT product scraping
│   ├── analyzer.py       # Pattern analysis
│   ├── prompt_builder.py # Gemini prompts
│   ├── gemini_automation.py # Gemini Web automation
│   ├── file_generator.py # PDF/Word generation
│   └── uploader.py       # TpT upload automation
│
└── extension/
    ├── manifest.json     # Extension config
    ├── popup.html        # Extension UI
    ├── popup.js          # Extension logic
    └── background.js     # Background worker
```

## Commands

| Command | Description |
|---------|-------------|
| `python main.py --demo` | Run demo mode |
| `python main.py --url=<url>` | Generate from URL |
| `run_server.bat` | Start server for extension |
| `python server.py` | Start server (manual) |

## Configuration

Edit `config.yaml` to customize:

```yaml
automation:
  wait_between_posts: 5  # minutes
  daily_limit: 10        # max products/day

browser:
  headless: false

filters:
  subjects: ["Math", "Reading", "Science"]
  grades: ["3rd Grade", "4th Grade", "5th Grade"]
```

## Notes

- 🔑 **No API key needed!** Uses Gemini Web (free)
- ✅ **AI Disclosure** is automatically checked on upload
- ⏱️ **Gemini takes 30-60 seconds** to generate content
- 📁 **Files saved** in `output/worksheets/`

## Requirements

- Python 3.8+
- Chrome/Chromium browser
- TpT Seller Account
- Google Account (for Gemini)

## License

MIT License - Use at your own risk!
