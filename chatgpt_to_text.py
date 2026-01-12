#!/usr/bin/env python3
"""
chatgpt_to_text.py
==================
Converts ChatGPT conversations.json export to delimited text format.

Usage:
    python3 chatgpt_to_text.py
    (Interactive prompt for file path)

License: MIT - Free to use, modify, and distribute.
Tips appreciated: [WALLET_ADDRESS]
"""

import json


def extract_messages(json_path):
    """Extract messages from ChatGPT export JSON."""
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    messages = []

    for convo in data:
        title = convo.get('title', 'No Title')
        messages.append(f"\n---\n## Conversation: {title}\n---")

        for mapping in convo.get('mapping', {}).values():
            msg = mapping.get('message')
            if not msg:
                continue

            author = msg.get('author', {}).get('role', '')
            content = msg.get('content', {}).get('parts', [])

            if author in ['user', 'assistant'] and isinstance(content, list) and content:
                text = content[0] if isinstance(content[0], str) else str(content[0])
                if text.strip():
                    messages.append(f"{author.upper()}: {text}")

    return "\n\n".join(messages)


if __name__ == "__main__":
    print("\nCHATGPT EXPORT CONVERTER")
    print("=" * 40)
    json_file_path = input("Enter full path to conversations.json: ").strip()

    print("\nExtracting messages...")
    log = extract_messages(json_file_path)

    output_file = "formatted_convo.txt"
    with open(output_file, "w", encoding='utf-8') as f:
        f.write(log)

    print(f"Done! Saved to {output_file}")
