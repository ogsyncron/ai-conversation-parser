#!/usr/bin/env python3
"""
grok_to_text.py
===============
Convert xAI/Grok export to text format compatible with unified_shard_pipeline.py

xAI exports structure:
  export_data/{uuid}/
  |- prod-mc-auth-mgmt-api.json  (skip)
  |- prod-mc-billing.json        (skip)
  +- prod-mc-asset-server/{content-uuid}/content  (the gold)

Content files are often hex-encoded JSON or raw JSON with message arrays.

Usage:
    python3 grok_to_text.py --export_dir /path/to/export_data
    python3 grok_to_text.py --export_dir /path/to/export_data --output grok_convos.txt

Output format matches ChatGPT/Anthropic style for pipeline compatibility.

License: MIT - Free to use, modify, and distribute.
Tips appreciated: [WALLET_ADDRESS]
"""

import os
import json
import binascii
import argparse
from pathlib import Path
from datetime import datetime


def decode_content(file_path: str) -> dict | list | None:
    """
    Decode xAI content file.

    Tries:
    1. Hex-encoded JSON (common for conversation dumps)
    2. Raw UTF-8 JSON (single object or array)
    3. JSONL (line-by-line JSON)
    4. Raw UTF-8 text

    Returns parsed data or None if binary/undecodable.
    """
    with open(file_path, 'rb') as f:
        content = f.read()

    # Skip empty files
    if not content:
        return None

    # Try 1: Hex decode -> JSON
    try:
        decoded = binascii.unhexlify(content).decode('utf-8')
        return json.loads(decoded)
    except (binascii.Error, UnicodeDecodeError, json.JSONDecodeError):
        pass

    # Try 2: Raw UTF-8 -> JSON (single object or array)
    try:
        text = content.decode('utf-8')
        return json.loads(text)
    except (UnicodeDecodeError, json.JSONDecodeError):
        pass

    # Try 3: JSONL (line-by-line JSON)
    try:
        text = content.decode('utf-8')
        lines = text.strip().split('\n')
        if len(lines) > 0:
            objects = []
            for line in lines:
                line = line.strip()
                if line:
                    try:
                        obj = json.loads(line)
                        objects.append(obj)
                    except json.JSONDecodeError:
                        continue
            if objects:
                return objects
    except UnicodeDecodeError:
        pass

    # Try 4: Raw UTF-8 text (not JSON)
    try:
        text = content.decode('utf-8')
        if text.strip():
            return {"raw_text": text}
    except UnicodeDecodeError:
        pass

    # Binary content (image, etc.) - skip
    return None


def extract_messages(data) -> list:
    """
    Extract message list from decoded content.

    Handles various xAI JSON structures:
    - Direct list of messages
    - Dict with 'messages' key
    - Dict with 'conversation' key
    - JSONL format with 'id' and 'text' keys
    - Nested structures
    """
    messages = []

    if isinstance(data, list):
        # Direct list of messages/objects
        for item in data:
            if isinstance(item, dict):
                # Check for JSONL format: {"id": ..., "text": ...}
                if 'text' in item and 'id' in item:
                    messages.append({'role': 'content', 'content': f"[{item.get('id', '')}] {item.get('text', '')}"})
                else:
                    role = item.get('role', item.get('sender', 'unknown'))
                    content = item.get('content', item.get('text', ''))
                    if content:
                        messages.append({'role': role, 'content': content})

    elif isinstance(data, dict):
        # Single JSONL entry: {"id": ..., "text": ...}
        if 'text' in data and 'id' in data:
            messages.append({'role': 'content', 'content': f"[{data.get('id', '')}] {data.get('text', '')}"})
        # Check common keys
        elif 'messages' in data:
            return extract_messages(data['messages'])
        elif 'conversation' in data:
            return extract_messages(data['conversation'])
        elif 'raw_text' in data:
            # Raw text content
            messages.append({'role': 'content', 'content': data['raw_text']})
        else:
            # Try to find any list that looks like messages
            for key, value in data.items():
                if isinstance(value, list) and len(value) > 0:
                    if isinstance(value[0], dict) and ('role' in value[0] or 'content' in value[0]):
                        return extract_messages(value)

    return messages


def process_export(export_dir: str, output_file: str, verbose: bool = True) -> dict:
    """
    Process entire xAI export directory.

    Returns stats dict.
    """
    export_path = Path(export_dir)
    stats = {
        'content_files_found': 0,
        'convos_extracted': 0,
        'messages_total': 0,
        'skipped_binary': 0,
        'errors': []
    }

    output_lines = []
    output_lines.append(f"# GROK EXPORT - Processed {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    output_lines.append(f"# Source: {export_dir}")
    output_lines.append("")

    # Find all 'content' files
    content_files = list(export_path.rglob('content'))
    stats['content_files_found'] = len(content_files)

    if verbose:
        print(f"Found {len(content_files)} content files")

    for content_path in sorted(content_files):
        try:
            data = decode_content(str(content_path))

            if data is None:
                stats['skipped_binary'] += 1
                continue

            messages = extract_messages(data)

            if messages:
                # Get UUID from path for conversation ID
                uuid = content_path.parent.name

                output_lines.append(f"\n---\n## Conversation: {uuid}\n---")

                for msg in messages:
                    role = msg['role'].upper()
                    if role in ['USER', 'HUMAN']:
                        role = 'USER'
                    elif role in ['ASSISTANT', 'GROK', 'AI']:
                        role = 'ASSISTANT'

                    content = msg['content']
                    if isinstance(content, str):
                        output_lines.append(f"{role}: {content}")
                        stats['messages_total'] += 1

                stats['convos_extracted'] += 1

                if verbose and stats['convos_extracted'] % 10 == 0:
                    print(f"  Processed {stats['convos_extracted']} conversations...")

        except Exception as e:
            stats['errors'].append(f"{content_path}: {str(e)}")

    # Write output
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('\n\n'.join(output_lines))

    if verbose:
        print(f"\nExtraction complete:")
        print(f"  Content files: {stats['content_files_found']}")
        print(f"  Conversations: {stats['convos_extracted']}")
        print(f"  Messages: {stats['messages_total']}")
        print(f"  Skipped (binary): {stats['skipped_binary']}")
        print(f"  Errors: {len(stats['errors'])}")
        print(f"\nOutput: {output_file}")

    return stats


def main():
    parser = argparse.ArgumentParser(
        description="Convert xAI/Grok export to text for unified_shard_pipeline.py",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --export_dir ./grok_export/ttl/30d/export_data/UUID
  %(prog)s --export_dir ./grok_export --output grok_convos.txt
  %(prog)s --export_dir ./grok_export -q

Output format is compatible with unified_shard_pipeline.py (ChatGPT-style).
        """
    )

    parser.add_argument(
        "--export_dir",
        required=True,
        help="Path to unzipped xAI export directory"
    )

    parser.add_argument(
        "--output", "-o",
        default="grok_convos.txt",
        help="Output text file (default: grok_convos.txt)"
    )

    parser.add_argument(
        "-q", "--quiet",
        action="store_true",
        help="Suppress progress output"
    )

    args = parser.parse_args()

    if not os.path.exists(args.export_dir):
        print(f"Error: Directory not found: {args.export_dir}")
        return 1

    stats = process_export(
        export_dir=args.export_dir,
        output_file=args.output,
        verbose=not args.quiet
    )

    if stats['errors']:
        print(f"\nErrors encountered:")
        for err in stats['errors'][:5]:
            print(f"  {err}")
        if len(stats['errors']) > 5:
            print(f"  ... and {len(stats['errors']) - 5} more")

    return 0


if __name__ == "__main__":
    exit(main())
