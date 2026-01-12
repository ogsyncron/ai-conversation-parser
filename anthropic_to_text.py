#!/usr/bin/env python3
"""
anthropic_to_text.py
====================
Converts Anthropic conversations.json export to delimited text format.

Usage:
    python3 anthropic_to_text.py conversations.json
    python3 anthropic_to_text.py conversations.json output.txt

License: MIT - Free to use, modify, and distribute.
Tips appreciated: [WALLET_ADDRESS]
"""

import json
import sys
from datetime import datetime

INPUT_FILE = "conversations.json"
OUTPUT_FILE = "anthropic_conversations.txt"


def parse_timestamp(ts):
    """Convert ISO timestamp to readable format."""
    try:
        dt = datetime.fromisoformat(ts.replace('Z', '+00:00'))
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except:
        return ts


def extract_message_text(msg):
    """Extract text from message, handling content blocks."""
    # Primary: use top-level 'text' field
    if msg.get('text'):
        return msg['text']
    # Fallback: concatenate content blocks
    if msg.get('content'):
        parts = []
        for block in msg['content']:
            if block.get('type') == 'text' and block.get('text'):
                parts.append(block['text'])
        return '\n'.join(parts)
    return ''


def convert_anthropic_export(input_path, output_path):
    """Convert Anthropic export JSON to text format."""
    print(f"Reading {input_path}...")

    with open(input_path, 'r', encoding='utf-8') as f:
        conversations = json.load(f)

    print(f"Found {len(conversations)} conversations")

    with open(output_path, 'w', encoding='utf-8') as out:
        for i, conv in enumerate(conversations):
            # Header
            title = conv.get('name', 'Untitled')
            created = parse_timestamp(conv.get('created_at', ''))

            out.write(f"## {title}\n")
            out.write(f"Created: {created}\n\n")

            # Messages
            messages = conv.get('chat_messages', [])
            for msg in messages:
                sender = msg.get('sender', 'unknown')
                role = 'USER' if sender == 'human' else 'ASSISTANT'
                text = extract_message_text(msg)

                if text.strip():
                    out.write(f"**{role}:**\n{text}\n\n")

            # Thread delimiter (except after last conversation)
            if i < len(conversations) - 1:
                out.write("\n---\n\n")

            if (i + 1) % 100 == 0:
                print(f"Processed {i + 1}/{len(conversations)}")

    print(f"Done. Output written to {output_path}")


if __name__ == "__main__":
    input_file = sys.argv[1] if len(sys.argv) > 1 else INPUT_FILE
    output_file = sys.argv[2] if len(sys.argv) > 2 else OUTPUT_FILE
    convert_anthropic_export(input_file, output_file)
