#!/usr/bin/env -S uv run
# /// script
# requires-python = ">=3.12"
# dependencies = ["pyyaml"]
# ///
"""Claude Code hook for enforcing agent rules.

Reads configuration from agent_rules.yaml (same directory)
and validates tool calls against defined rules.

Exit codes:
  0 - Allow (rule passed or no matching rule)
  2 - Block (rule failed, stderr contains message for Claude)
"""

import json
import re
import subprocess
import sys
from pathlib import Path

import yaml


def load_config() -> dict:
    """Load rules configuration from agent_rules.yaml."""
    config_path = Path(__file__).parent / "agent_rules.yaml"
    if not config_path.exists():
        return {"rules": [], "settings": {"enabled": False}}
    return yaml.safe_load(config_path.read_text())


def matches_trigger(rule: dict, tool_name: str, tool_input: dict) -> bool:
    """Check if a rule's trigger matches the current tool call."""
    trigger = rule.get("trigger", {})

    # Check tool name (supports pipe-separated list like "Edit|Write")
    tool_pattern = trigger.get("tool", "")
    if tool_pattern:
        tools = tool_pattern.split("|")
        if tool_name not in tools:
            return False

    # Check command pattern (for Bash tool)
    if tool_name == "Bash" and "pattern" in trigger:
        command = tool_input.get("command", "")
        if not re.search(trigger["pattern"], command):
            return False

    return True


def check_regex(
    check: dict,
    tool_input: dict,
    docs: dict,
    msg: str,
) -> tuple[bool, str]:
    """Run regex check on tool input."""
    command = tool_input.get("command", "")
    content = tool_input.get("content", "") or tool_input.get("new_string", "")
    text = command + "\n" + content

    pattern = check.get("pattern", "")
    action = check.get("action", "block")
    matched = bool(re.search(pattern, text, re.IGNORECASE | re.MULTILINE))

    if action == "block" and matched:
        return False, format_message(msg, docs)
    if action == "require" and not matched:
        return False, format_message(msg, docs)
    return True, ""


def check_regex_all(
    check: dict,
    tool_input: dict,
    docs: dict,
    msg: str,
) -> tuple[bool, str]:
    """Run check that ALL regex patterns match."""
    command = tool_input.get("command", "")
    patterns = check.get("patterns", [])
    action = check.get("action", "require")
    all_matched = all(re.search(p, command, re.IGNORECASE) for p in patterns)

    if action == "require" and not all_matched:
        return False, format_message(msg, docs)
    return True, ""


def check_command(check: dict, docs: dict, msg: str) -> tuple[bool, str]:
    """Run external command check."""
    cmd = check.get("cmd", "")
    cwd = Path(__file__).parent.parent.parent

    try:
        result = subprocess.run(  # noqa: S602
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
            cwd=cwd,
        )
        output = result.stdout.strip()
        expect = check.get("expect", "")

        if expect == "non_empty" and (not output or output in ("null", "[]", "{}")):
            return False, format_message(msg, docs)
        if expect == "success" and result.returncode != 0:
            # Include stderr in message if available
            err_detail = result.stderr.strip() if result.stderr else output
            return False, format_message(msg, docs) + f"\n\nDetails: {err_detail}"

    except (subprocess.TimeoutExpired, OSError):
        pass  # Fail open on errors

    return True, ""


def run_check(rule: dict, tool_input: dict, docs: dict) -> tuple[bool, str]:
    """Run the check for a rule. Returns (passed, message)."""
    check = rule.get("check", {})
    check_type = check.get("type", "")
    msg = rule.get("message", "Rule violated")

    if check_type == "regex":
        return check_regex(check, tool_input, docs, msg)
    if check_type == "regex_all":
        return check_regex_all(check, tool_input, docs, msg)
    if check_type == "command":
        return check_command(check, docs, msg)

    return True, ""


def format_message(template: str, docs: dict) -> str:
    """Format message template with doc references."""
    for key, value in docs.items():
        template = template.replace(f"{{docs.{key}}}", value)
    return template


def main() -> None:
    """Execute the hook validation."""
    try:
        input_data = json.load(sys.stdin)
    except json.JSONDecodeError:
        sys.exit(0)

    tool_name = input_data.get("tool_name", "")
    tool_input = input_data.get("tool_input", {})
    hook_event = input_data.get("hook_event_name", "PreToolUse")

    config = load_config()
    if not config.get("settings", {}).get("enabled", True):
        sys.exit(0)

    docs = config.get("docs", {})

    for rule in config.get("rules", []):
        if not rule.get("enabled", True):
            continue

        rule_hook = rule.get("trigger", {}).get("hook", "PreToolUse")
        if rule_hook != hook_event:
            continue

        if not matches_trigger(rule, tool_name, tool_input):
            continue

        passed, message = run_check(rule, tool_input, docs)
        if not passed:
            print(message, file=sys.stderr)  # noqa: T201
            sys.exit(2)

    sys.exit(0)


if __name__ == "__main__":
    main()
