# AI Conversation Export Parser & Chunk Tool

A collection of Python utilities for processing AI conversation exports from ChatGPT, Anthropic (Claude), and xAI (Grok).

## Disclaimer

Community-shared utility code. Use at your own risk; no warranties.

## What's Included

| Tool | Purpose |
|------|---------|
| `unified_shard_pipeline.py` | Full pipeline: JSON -> text -> split -> clean -> chunk -> bundle |
| `chatgpt_to_text.py` | Convert ChatGPT export to text |
| `anthropic_to_text.py` | Convert Anthropic/Claude export to text |
| `grok_to_text.py` | Convert xAI/Grok export to text |
| `extract_code_blocks.py` | Extract code blocks from markdown files |

## Quick Start

### Full Pipeline (Recommended)

```bash
# Process ChatGPT or Anthropic export in one command
python3 unified_shard_pipeline.py ~/Downloads/conversations.json

# Custom output directory
python3 unified_shard_pipeline.py ~/Downloads/conversations.json -o ./my_output

# Customize chunk size
python3 unified_shard_pipeline.py ~/Downloads/conversations.json --chunk-lines 500
```

### Individual Converters

```bash
# ChatGPT
python3 chatgpt_to_text.py

# Anthropic/Claude
python3 anthropic_to_text.py conversations.json output.txt

# xAI/Grok
python3 grok_to_text.py --export_dir ./grok_export --output grok_convos.txt
```

### Extract Code Blocks

```bash
python3 extract_code_blocks.py
# Follow the prompt to specify folder
```

## Requirements

- Python 3.10+
- No external dependencies (uses only standard library)

## How to Get Your Data

### ChatGPT
1. Go to Settings -> Data controls -> Export data
2. Download the zip, extract `conversations.json`

### Anthropic/Claude
1. Go to Settings -> Account -> Export conversation history
2. Download `conversations.json`

### xAI/Grok
1. Request data export from xAI
2. Unzip to get `export_data/` directory structure

## Output Structure

The unified pipeline creates:

```
shard_output/
├── 01_formatted/     # Raw text extraction
├── 02_split/         # Individual conversation files
├── 03_cleaned/       # Noise removed (ChatGPT only)
├── 04_chunked/       # Memory-sized chunks
└── 05_bundled/       # Single combined file
```

## License

MIT License - Free to use, modify, and distribute.

## Support

Optional tips appreciated to support open-source development. No pressure — the code is free forever.

- **BTC:** `bc1q6qsuzy3gg37m45nw3r4gkys9p3qca8e9ufm3n4`
