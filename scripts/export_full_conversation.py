"""
Export Full Conversation Transcript to Markdown
Extracts all user prompts, AI responses, technical decisions, code changes,
errors, debugging steps, and pending tasks from transcript_full.jsonl into a
comprehensive, fully detailed Markdown document.
"""

import os
import sys
import json
import re
from datetime import datetime

TRANSCRIPT_PATH = r"C:\Users\pilta\.gemini\antigravity\brain\aaaa4c88-f5a8-4c17-891e-cb51ef72c318\.system_generated\logs\transcript_full.jsonl"
OUTPUT_MD_PATH = r"c:\Users\pilta\Desktop\VillageD\COMPLETE_CONVERSATION_HISTORY.md"
ARTIFACT_MD_PATH = r"C:\Users\pilta\.gemini\antigravity\brain\aaaa4c88-f5a8-4c17-891e-cb51ef72c318\COMPLETE_CONVERSATION_HISTORY.md"


def clean_xml_tags(text: str) -> str:
    """Removes or cleans system packaging tags if needed, keeping readable content."""
    if not text:
        return ""
    # Strip <USER_REQUEST> wrapper if present to make header clean
    text = re.sub(r"^<USER_REQUEST>\s*", "", text)
    text = re.sub(r"\s*</USER_REQUEST>$", "", text)
    return text.strip()


def format_tool_call(call: dict) -> str:
    name = call.get("name", "tool")
    args = call.get("args", {})
    md = []
    
    if name == "run_command":
        cmd = args.get("CommandLine", "")
        summary = args.get("toolSummary", "Run command")
        md.append(f"**Action ({summary}):**\n```powershell\n{cmd}\n```")
    elif name == "write_file":
        path = args.get("Path", "")
        content = args.get("Content", "")
        basename = os.path.basename(path)
        # If very large file, show preview or full
        md.append(f"**Created File:** `{path}`\n")
        # Format code block according to extension
        ext = os.path.splitext(path)[1].replace(".", "") or "text"
        if len(content) > 10000:
            md.append(f"``` {ext}\n{content[:5000]}\n\n... [Content truncated in export: total {len(content)} chars] ...\n\n{content[-2000:]}\n```")
        else:
            md.append(f"```{ext}\n{content}\n```")
    elif name == "edit_file":
        path = args.get("Path", "")
        target = args.get("Target", "")
        replacement = args.get("Replacement", "")
        md.append(f"**Edited File:** `{path}`\n")
        md.append(f"- **Target to Replace:**\n```\n{target}\n```\n")
        md.append(f"- **Replacement Content:**\n```\n{replacement}\n```\n")
    elif name == "read_file":
        path = args.get("Path", "")
        start = args.get("StartLine", 1)
        end = args.get("EndLine", "end")
        md.append(f"*Read File:* `{path}` (Lines {start}-{end})")
    elif name == "update_focus":
        focus = args.get("focus", "")
        md.append(f"**Focus Update:** *{focus}*")
    elif name == "update_steps":
        steps = args.get("steps", [])
        step_strs = [f"- [{'x' if s.get('status') == 'done' else ' '}] {s.get('title')} ({s.get('status')})" for s in steps]
        md.append("**Execution Plan Steps:**\n" + "\n".join(step_strs))
    else:
        md.append(f"**Tool Call:** `{name}` with arguments: `{json.dumps(args, indent=2)[:500]}`")
        
    return "\n".join(md)


def main():
    print(f"Reading transcript from {TRANSCRIPT_PATH}...")
    if not os.path.exists(TRANSCRIPT_PATH):
        print(f"Error: {TRANSCRIPT_PATH} not found!")
        sys.exit(1)

    records = []
    with open(TRANSCRIPT_PATH, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    records.append(json.loads(line))
                except Exception as e:
                    pass

    print(f"Loaded {len(records)} records from transcript.")

    # Group into turns / phases
    # Each turn starts with a user prompt
    turns = []
    current_turn = None

    for rec in records:
        source = rec.get("source")
        msg_type = rec.get("type")
        content = rec.get("content") or ""

        # Identify User Input
        if source == "USER_EXPLICIT" or msg_type == "USER_INPUT":
            # Check if this is a real user prompt vs internal system prompt
            if not content.startswith("<SYSTEM_MESSAGE>"):
                if current_turn is not None:
                    turns.append(current_turn)
                current_turn = {
                    "step_index": rec.get("step_index", 0),
                    "timestamp": rec.get("created_at", ""),
                    "user_prompt": clean_xml_tags(content),
                    "ai_items": []
                }
                continue

        # Add to current turn if active
        if current_turn is not None:
            current_turn["ai_items"].append(rec)

    if current_turn is not None:
        turns.append(current_turn)

    print(f"Identified {len(turns)} major interaction turns across the conversation.")

    # Now generate the Markdown output
    md_lines = []
    md_lines.append("# Complete Project Conversation History & Technical Audit")
    md_lines.append("\n**Project Title:** Explainable AI-Based Village Development Planning and Budget Optimization Simulator  ")
    md_lines.append("**Geographical Scope:** 13 Rural Talukas of Nagpur District, Maharashtra, India (1,859 Authentic Census 2011 Villages)  ")
    md_lines.append("**Conversation ID:** `aaaa4c88-f5a8-4c17-891e-cb51ef72c318`  ")
    md_lines.append(f"**Export Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  ")
    md_lines.append(f"**Total User Turns Documented:** {len(turns)}  ")
    md_lines.append(f"**Total Raw Interaction Steps:** {len(records)}  \n")
    md_lines.append("---\n")

    # Table of Contents
    md_lines.append("## Table of Contents")
    for idx, t in enumerate(turns, 1):
        prompt_preview = t["user_prompt"].split("\n")[0][:90].replace("[", "").replace("]", "")
        md_lines.append(f"{idx}. [Turn {idx}: {prompt_preview}](#turn-{idx})")
    md_lines.append("\n---\n")

    # Generate each turn in detail
    for idx, t in enumerate(turns, 1):
        md_lines.append(f"<a id=\"turn-{idx}\"></a>")
        md_lines.append(f"## Turn {idx}: {t['timestamp']}")
        md_lines.append(f"**Step Index:** `{t['step_index']}`\n")
        
        # 1. User Prompt
        md_lines.append("### 👤 User Prompt")
        md_lines.append("```text")
        md_lines.append(t["user_prompt"])
        md_lines.append("```\n")

        # 2. AI Execution, Decisions, Tools, and Responses
        md_lines.append("### 🤖 Assistant Execution & Responses\n")

        for item in t["ai_items"]:
            item_source = item.get("source")
            item_type = item.get("type")
            content = item.get("content") or ""
            thinking = item.get("thinking") or ""
            tool_calls = item.get("tool_calls") or []

            # Technical decisions / thinking
            if thinking:
                md_lines.append("#### 🧠 Technical Reasoning & Planning")
                # Wrap long thinking in blockquote or details
                clean_think = thinking.strip()
                if len(clean_think) > 3000:
                    md_lines.append("<details><summary>Click to expand agent reasoning & architectural thoughts</summary>\n")
                    md_lines.append(clean_think)
                    md_lines.append("\n</details>\n")
                else:
                    md_lines.append(f"> {clean_think.replace(chr(10), chr(10) + '> ')}\n")

            # Tool Calls (Code changes, commands, file operations)
            if tool_calls:
                md_lines.append("#### ⚙️ Tool Actions & Code Operations")
                for call in tool_calls:
                    md_lines.append(format_tool_call(call))
                    md_lines.append("")

            # System execution outputs / error logs
            if item_source == "SYSTEM" or item_type in ["SYSTEM_MESSAGE", "ERROR_MESSAGE"]:
                clean_content = content.strip()
                if "error" in clean_content.lower() or "fail" in clean_content.lower() or "exception" in clean_content.lower():
                    md_lines.append("#### ⚠️ System Execution Output / Error Log")
                else:
                    md_lines.append("#### 📋 System Execution Output")
                
                if len(clean_content) > 4000:
                    md_lines.append("```text")
                    md_lines.append(clean_content[:2000] + "\n\n... [Log truncated: view full log in system directory] ...\n\n" + clean_content[-1500:])
                    md_lines.append("```\n")
                else:
                    md_lines.append("```text")
                    md_lines.append(clean_content)
                    md_lines.append("```\n")

            # AI visible response text
            if item_source == "MODEL" and content:
                # Avoid duplicate printing if content is just a tool call summary
                if content.strip():
                    md_lines.append("#### 💬 AI Visible Response")
                    md_lines.append(content.strip())
                    md_lines.append("\n")

        md_lines.append("---\n")

    full_markdown = "\n".join(md_lines)
    print(f"Generated Markdown document of length {len(full_markdown)} characters ({len(md_lines)} lines).")

    # Write to workspace
    print(f"Writing to workspace: {OUTPUT_MD_PATH}...")
    with open(OUTPUT_MD_PATH, "w", encoding="utf-8") as f:
        f.write(full_markdown)

    # Write to artifacts
    print(f"Writing to artifacts: {ARTIFACT_MD_PATH}...")
    with open(ARTIFACT_MD_PATH, "w", encoding="utf-8") as f:
        f.write(full_markdown)

    print("Successfully exported complete conversation history to both locations!")


if __name__ == "__main__":
    main()
