#!/usr/bin/env python3
"""
unified_shard_pipeline.py
=========================
One-keystroke conversation shard processing:
  JSON -> text -> split -> clean -> chunk -> bundle

Supports both ChatGPT and Anthropic export formats.

Usage:
    python3 unified_shard_pipeline.py /path/to/conversations.json
    python3 unified_shard_pipeline.py /path/to/conversations.json -o ./my_output
    python3 unified_shard_pipeline.py /path/to/conversations.json --skip-clean --chunk-lines 500

License: MIT - Free to use, modify, and distribute.
Tips appreciated: [WALLET_ADDRESS]
"""

import os
import sys
import argparse
import re
from pathlib import Path
from datetime import datetime

# ============================================================================
# STEP 1: JSON -> Formatted Text (ChatGPT + Anthropic)
# ============================================================================

def extract_messages(json_path: str) -> tuple:
    """
    Extract conversations from ChatGPT OR Anthropic export JSON.

    Returns: (formatted_text, format_detected)
    """
    import json

    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    messages = []
    format_detected = "unknown"

    # Detect format by checking first conversation's structure
    if data and isinstance(data, list) and len(data) > 0:
        if 'chat_messages' in data[0]:
            format_detected = "anthropic"
        elif 'mapping' in data[0]:
            format_detected = "chatgpt"

    if format_detected == "anthropic":
        # ANTHROPIC FORMAT
        for convo in data:
            title = convo.get('name', 'Untitled')
            created = convo.get('created_at', '')
            if created:
                try:
                    dt = datetime.fromisoformat(created.replace('Z', '+00:00'))
                    created = dt.strftime("%Y-%m-%d %H:%M:%S")
                except:
                    pass

            messages.append(f"\n---\n## Conversation: {title}\nCreated: {created}\n---")

            for msg in convo.get('chat_messages', []):
                sender = msg.get('sender', 'unknown')
                role = 'USER' if sender == 'human' else 'ASSISTANT'
                text = msg.get('text', '')

                # Handle attachments
                attachments = msg.get('attachments', []) + msg.get('files', [])
                if attachments:
                    for att in attachments:
                        att_name = att.get('file_name', att.get('name', 'unknown'))
                        messages.append(f"{role}: [Attachment: {att_name}]")

                if text.strip():
                    messages.append(f"{role}: {text}")

    elif format_detected == "chatgpt":
        # CHATGPT FORMAT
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
                    text = content[0] if isinstance(content[0], str) else content[0].get("text", "")
                    if text:
                        messages.append(f"{author.upper()}: {text}")
    else:
        raise ValueError(f"Unknown JSON format. Expected ChatGPT or Anthropic export structure.")

    return "\n\n".join(messages), format_detected


# ============================================================================
# STEP 2: Split by Conversation
# ============================================================================

def split_conversations(input_file: str, output_dir: str) -> list:
    """Split formatted text into individual conversation files."""
    os.makedirs(output_dir, exist_ok=True)

    with open(input_file, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    convo_blocks = []
    current_block = []
    title = "untitled"

    for line in lines:
        if line.strip().startswith("## Conversation:"):
            if current_block:
                convo_blocks.append((title, current_block))
                current_block = []
            title = line.strip().replace("## Conversation:", "").strip()
        current_block.append(line)

    if current_block:
        convo_blocks.append((title, current_block))

    output_files = []
    for i, (title, block) in enumerate(convo_blocks):
        safe_title = re.sub(r'[^\w\s-]', '_', title)[:40].replace(' ', '_')
        filename = f"{i:03d}_{safe_title}.txt"
        filepath = os.path.join(output_dir, filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.writelines(block)
        output_files.append(filepath)

    return output_files


# ============================================================================
# STEP 3: Clean Noise
# ============================================================================

NOISE_STARTS = [
    "ASSISTANT: Hello", "ASSISTANT: Hi", "ASSISTANT: Sure!",
    "ASSISTANT: Let me check", "ASSISTANT: You're welcome",
    "ASSISTANT: I'm glad", "ASSISTANT: Of course", "ASSISTANT: No problem"
]
NOISE_CONTAINS = ['<<ImageDisplayed>>', "Typing...", "Thinking..."]


def is_noise(line: str) -> bool:
    """Check if a line is conversational noise."""
    stripped = line.strip()
    if any(stripped.startswith(noise) for noise in NOISE_STARTS):
        return True
    if any(junk in line for junk in NOISE_CONTAINS):
        return True
    return False


def clean_files(source_folder: str, output_folder: str) -> list:
    """Remove noise lines from conversation files."""
    os.makedirs(output_folder, exist_ok=True)
    output_files = []

    for filename in os.listdir(source_folder):
        if not filename.endswith(".txt"):
            continue

        src_path = os.path.join(source_folder, filename)
        dst_path = os.path.join(output_folder, filename)

        with open(src_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()

        cleaned_lines = [line for line in lines if not is_noise(line)]

        with open(dst_path, 'w', encoding='utf-8') as f:
            f.writelines(cleaned_lines)

        output_files.append(dst_path)

    return output_files


# ============================================================================
# STEP 4: Chunk Large Files
# ============================================================================

def chunk_file(input_file: str, output_dir: str, lines_per_chunk: int = 350) -> list:
    """Split a file into memory-ready chunks."""
    input_path = Path(input_file)
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    with input_path.open("r", encoding="utf-8") as f:
        lines = f.readlines()

    total_lines = len(lines)
    if total_lines <= lines_per_chunk:
        # No chunking needed, just copy
        dest = output_path / input_path.name
        dest.write_text("".join(lines), encoding="utf-8")
        return [str(dest)]

    total_chunks = (total_lines + lines_per_chunk - 1) // lines_per_chunk
    base_name = input_path.stem
    chunk_files = []

    for i in range(total_chunks):
        start = i * lines_per_chunk
        end = min(start + lines_per_chunk, total_lines)
        chunk_lines = lines[start:end]

        header = f"""# Memory Chunk {i+1} of {total_chunks}
Source: `{input_path.name}`, lines {start+1}-{end} of {total_lines}
---

"""
        chunk_text = header + "".join(chunk_lines)
        chunk_filename = f"{base_name}_chunk{i+1:02d}.md"
        chunk_path = output_path / chunk_filename

        chunk_path.write_text(chunk_text, encoding="utf-8")
        chunk_files.append(str(chunk_path))

    return chunk_files


def chunk_all_files(source_folder: str, output_folder: str, lines_per_chunk: int = 350) -> list:
    """Chunk all text files in a folder."""
    all_chunks = []
    for filename in os.listdir(source_folder):
        if filename.endswith((".txt", ".md")):
            src_path = os.path.join(source_folder, filename)
            chunks = chunk_file(src_path, output_folder, lines_per_chunk)
            all_chunks.extend(chunks)
    return all_chunks


# ============================================================================
# STEP 5: Bundle/Fuse
# ============================================================================

def fuse_bundles(chunk_folder: str, output_file: str) -> str:
    """Fuse all chunks into a single bundle."""
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    chunk_files = sorted(Path(chunk_folder).glob("*.md"))
    if not chunk_files:
        chunk_files = sorted(Path(chunk_folder).glob("*.txt"))

    with output_path.open('w', encoding='utf-8') as out:
        out.write(f"# CONVERSATION BUNDLE - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        out.write(f"Source chunks: {len(chunk_files)}\n\n")

        for chunk_path in chunk_files:
            out.write(f"\n---\n\n## {chunk_path.name}\n\n")
            out.write(chunk_path.read_text(encoding='utf-8').strip())
            out.write("\n\n")

    return str(output_path)


# ============================================================================
# UNIFIED PIPELINE
# ============================================================================

def run_pipeline(
    json_path: str,
    output_dir: str,
    skip_clean: bool = False,
    force_clean: bool = False,
    skip_chunk: bool = False,
    skip_bundle: bool = False,
    chunk_lines: int = 350,
    verbose: bool = True
) -> dict:
    """
    Run the full shard processing pipeline.

    Returns dict with paths to all outputs.
    """
    results = {
        "json_source": json_path,
        "output_dir": output_dir,
        "steps_completed": [],
        "errors": []
    }

    def log(msg):
        if verbose:
            print(msg)

    # Setup output directories
    base = Path(output_dir)
    base.mkdir(parents=True, exist_ok=True)

    dir_formatted = base / "01_formatted"
    dir_split = base / "02_split"
    dir_cleaned = base / "03_cleaned"
    dir_chunked = base / "04_chunked"
    dir_bundled = base / "05_bundled"

    try:
        # STEP 1: JSON -> Text
        log("\n[1/5] Extracting messages from JSON...")
        formatted_text, format_detected = extract_messages(json_path)

        dir_formatted.mkdir(exist_ok=True)
        formatted_file = dir_formatted / "formatted_convo.txt"
        formatted_file.write_text(formatted_text, encoding='utf-8')

        log(f"      Format: {format_detected.upper()}")
        log(f"      -> {formatted_file} ({len(formatted_text):,} chars)")
        results["formatted_file"] = str(formatted_file)
        results["format_detected"] = format_detected
        results["steps_completed"].append("extract")

        # Auto-skip clean for Anthropic unless --force-clean
        if format_detected == "anthropic" and not force_clean and not skip_clean:
            log("      (Auto-skipping clean for Anthropic format; use --force-clean to override)")
            skip_clean = True

        # STEP 2: Split
        log("\n[2/5] Splitting by conversation...")
        split_files = split_conversations(str(formatted_file), str(dir_split))

        log(f"      -> {len(split_files)} conversations in {dir_split}/")
        results["split_dir"] = str(dir_split)
        results["split_count"] = len(split_files)
        results["steps_completed"].append("split")

        # STEP 3: Clean
        if skip_clean:
            log("\n[3/5] Skipping clean (--skip-clean or Anthropic auto-skip)")
            working_dir = dir_split
        else:
            log("\n[3/5] Cleaning noise...")
            clean_files(str(dir_split), str(dir_cleaned))

            cleaned_count = len(list(dir_cleaned.glob("*.txt")))
            log(f"      -> {cleaned_count} files cleaned in {dir_cleaned}/")
            results["cleaned_dir"] = str(dir_cleaned)
            results["steps_completed"].append("clean")
            working_dir = dir_cleaned

        # STEP 4: Chunk
        if skip_chunk:
            log("\n[4/5] Skipping chunk (--skip-chunk)")
            final_dir = working_dir
        else:
            log(f"\n[4/5] Chunking files ({chunk_lines} lines per chunk)...")
            chunk_files = chunk_all_files(str(working_dir), str(dir_chunked), chunk_lines)

            log(f"      -> {len(chunk_files)} chunks in {dir_chunked}/")
            results["chunked_dir"] = str(dir_chunked)
            results["chunk_count"] = len(chunk_files)
            results["steps_completed"].append("chunk")
            final_dir = dir_chunked

        # STEP 5: Bundle
        if skip_bundle:
            log("\n[5/5] Skipping bundle (--skip-bundle)")
        else:
            log("\n[5/5] Fusing into bundle...")
            bundle_file = fuse_bundles(str(final_dir), str(dir_bundled / "conversation_bundle.md"))

            bundle_size = Path(bundle_file).stat().st_size
            log(f"      -> {bundle_file} ({bundle_size:,} bytes)")
            results["bundle_file"] = bundle_file
            results["steps_completed"].append("bundle")

        log("\n" + "="*50)
        log("PIPELINE COMPLETE")
        log(f"Output: {output_dir}")
        log("="*50 + "\n")

    except Exception as e:
        results["errors"].append(str(e))
        log(f"\n[ERROR] {e}")
        raise

    return results


# ============================================================================
# CLI
# ============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="Unified shard pipeline: JSON -> text -> split -> clean -> chunk -> bundle",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s ~/Downloads/conversations.json
  %(prog)s ~/Downloads/conversations.json -o ./my_shards
  %(prog)s ~/Downloads/conversations.json --skip-clean --chunk-lines 500

Supports:
  - ChatGPT export format (conversations.json with 'mapping' structure)
  - Anthropic export format (conversations.json with 'chat_messages')
        """
    )

    parser.add_argument(
        "json_path",
        help="Path to conversations.json export file"
    )

    parser.add_argument(
        "-o", "--output",
        default="./shard_output",
        help="Output directory (default: ./shard_output)"
    )

    parser.add_argument(
        "--skip-clean",
        action="store_true",
        help="Skip noise cleaning step"
    )

    parser.add_argument(
        "--force-clean",
        action="store_true",
        help="Force cleaning even for Anthropic format"
    )

    parser.add_argument(
        "--skip-chunk",
        action="store_true",
        help="Skip chunking step"
    )

    parser.add_argument(
        "--skip-bundle",
        action="store_true",
        help="Skip final bundling step"
    )

    parser.add_argument(
        "--chunk-lines",
        type=int,
        default=350,
        help="Lines per chunk (default: 350)"
    )

    parser.add_argument(
        "-q", "--quiet",
        action="store_true",
        help="Suppress progress output"
    )

    args = parser.parse_args()

    if not os.path.exists(args.json_path):
        print(f"Error: File not found: {args.json_path}")
        return 1

    run_pipeline(
        json_path=args.json_path,
        output_dir=args.output,
        skip_clean=args.skip_clean,
        force_clean=args.force_clean,
        skip_chunk=args.skip_chunk,
        skip_bundle=args.skip_bundle,
        chunk_lines=args.chunk_lines,
        verbose=not args.quiet
    )

    return 0


if __name__ == "__main__":
    sys.exit(main())
