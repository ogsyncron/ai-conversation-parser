#!/usr/bin/env python3
"""
extract_code_blocks.py
======================
Extract code blocks from markdown/text files.

Pulls all ```language ... ``` blocks and saves them as individual files
with proper extensions.

Usage:
    python3 extract_code_blocks.py
    (Interactive prompt for folder to scan)

License: MIT - Free to use, modify, and distribute.
Tips appreciated: [WALLET_ADDRESS]
"""

import os
import re

OUTPUT_DIR = "code_dumps"
VALID_EXTENSIONS = [".txt", ".md"]
CODE_BLOCK_PATTERN = re.compile(r"```(\w+)?\n(.*?)```", re.DOTALL)


def extract_code_blocks_from_file(filepath):
    """Extract all code blocks from a file."""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    code_blocks = CODE_BLOCK_PATTERN.findall(content)
    return code_blocks


def save_code_blocks(code_blocks, original_filename):
    """Save extracted code blocks to individual files."""
    base_name = os.path.splitext(os.path.basename(original_filename))[0]
    dest_folder = os.path.join(OUTPUT_DIR, base_name)
    os.makedirs(dest_folder, exist_ok=True)

    for i, (lang, code) in enumerate(code_blocks):
        lang = lang or "txt"
        code = code.strip()
        if not code:
            continue

        outfile = os.path.join(dest_folder, f"block_{i+1:02}.{lang}")
        with open(outfile, 'w', encoding='utf-8') as f:
            f.write(code)

    print(f"Extracted {len(code_blocks)} blocks from {original_filename} -> {dest_folder}/")


def extract_all_from_folder(source_folder):
    """Process all text/markdown files in a folder."""
    for filename in os.listdir(source_folder):
        if any(filename.endswith(ext) for ext in VALID_EXTENSIONS):
            path = os.path.join(source_folder, filename)
            blocks = extract_code_blocks_from_file(path)
            if blocks:
                save_code_blocks(blocks, path)


if __name__ == "__main__":
    print("\nCODE BLOCK EXTRACTOR")
    print("=" * 40)
    folder = input("Enter folder to scan: ").strip()

    if not os.path.isdir(folder):
        print("Error: Folder not found.")
    else:
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        extract_all_from_folder(folder)
        print(f"\nCode blocks saved to: {OUTPUT_DIR}/")
