#!/usr/bin/env -S uv run
# /// script
# requires-python = ">=3.12"
# dependencies = ["requests", "rich", "pyyaml"]
# ///
"""gt - A Gitea CLI tool (like gh for GitHub).

Configuration is read from .gt.yaml in the repository root.
"""

import argparse
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import requests
import yaml
from rich.console import Console

console = Console()


def load_config() -> dict:
    """Load configuration from .gt.yaml in repo root."""
    git_root = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()

    if not git_root:
        console.print("[red]Error: not in a git repository[/red]")
        sys.exit(1)

    config_path = Path(git_root) / ".gt.yaml"
    if not config_path.exists():
        console.print(f"[red]Config not found:[/red] {config_path}")
        console.print("Run setup.sh or create .gt.yaml with:")
        console.print("  gitea_url: http://localhost:3030")
        console.print("  repo: user/repo")
        console.print("  token_file: ~/tools/gitea/agent_token_full")
        sys.exit(1)

    return yaml.safe_load(config_path.read_text())


def load_token(config: dict) -> str:
    """Load Gitea API token from file."""
    token_path = Path(config.get("token_file", "~/tools/gitea/agent_token_full")).expanduser()

    if not token_path.exists():
        console.print(f"[red]Token file not found:[/red] {token_path}")
        sys.exit(1)

    token = token_path.read_text().strip()
    if not token:
        console.print("[red]Token file is empty[/red]")
        sys.exit(1)

    return token


def git(cmd: list[str]) -> str:
    """Run a git command and return output."""
    result = subprocess.run(
        ["git", *cmd],
        capture_output=True,
        text=True,
        check=False,
    )
    return result.stdout.strip()


def api_get(config: dict, token: str, endpoint: str) -> dict | list:
    """Make a GET request to Gitea API."""
    url = config["gitea_url"]
    repo = config["repo"]
    resp = requests.get(
        f"{url}/api/v1/repos/{repo}/{endpoint}",
        headers={"Authorization": f"token {token}"},
        timeout=30,
    )
    if not resp.ok:
        console.print(f"[red]API error:[/red] {resp.text}")
        sys.exit(1)
    return resp.json()


def api_post(config: dict, token: str, endpoint: str, data: dict) -> dict:
    """Make a POST request to Gitea API."""
    url = config["gitea_url"]
    repo = config["repo"]
    resp = requests.post(
        f"{url}/api/v1/repos/{repo}/{endpoint}",
        headers={"Authorization": f"token {token}", "Content-Type": "application/json"},
        json=data,
        timeout=30,
    )
    if not resp.ok:
        console.print(f"[red]API error:[/red] {resp.text}")
        sys.exit(1)
    return resp.json()


def api_patch(config: dict, token: str, endpoint: str, data: dict) -> dict:
    """Make a PATCH request to Gitea API."""
    url = config["gitea_url"]
    repo = config["repo"]
    resp = requests.patch(
        f"{url}/api/v1/repos/{repo}/{endpoint}",
        headers={"Authorization": f"token {token}", "Content-Type": "application/json"},
        json=data,
        timeout=30,
    )
    if not resp.ok:
        console.print(f"[red]API error:[/red] {resp.text}")
        sys.exit(1)
    return resp.json()


# --- Screenshot Helpers ---


@dataclass
class ScreenshotPair:
    """A labeled before/after screenshot pair (either can be None for single image)."""

    label: str
    before_path: Path | None
    after_path: Path | None


def parse_pair(pair_str: str) -> ScreenshotPair:
    """Parse 'Label:before.png:after.png' into ScreenshotPair."""
    parts = pair_str.rsplit(":", 2)
    expected_parts = 3
    if len(parts) != expected_parts:
        console.print(
            f"[red]Invalid pair format:[/red] {pair_str}\n"
            "Expected: 'Label:before.png:after.png' (either path can be empty)",
        )
        sys.exit(1)

    label, before, after = parts

    if not before and not after:
        console.print(f"[red]Invalid pair:[/red] {pair_str}")
        console.print("At least one image path required")
        sys.exit(1)

    return ScreenshotPair(
        label=label,
        before_path=Path(before).resolve() if before else None,
        after_path=Path(after).resolve() if after else None,
    )


def validate_paths(pairs: list[ScreenshotPair]) -> None:
    """Validate all screenshot files exist."""
    missing = []
    for pair in pairs:
        if pair.before_path and not pair.before_path.exists():
            missing.append(str(pair.before_path))
        if pair.after_path and not pair.after_path.exists():
            missing.append(str(pair.after_path))

    if missing:
        console.print("[red]Missing files:[/red]")
        for path in missing:
            console.print(f"  - {path}")
        sys.exit(1)


def upload_attachment(config: dict, token: str, comment_id: int, file_path: Path) -> str:
    """Upload an image to a comment, return the browser_download_url."""
    url = config["gitea_url"]
    repo = config["repo"]
    endpoint = f"{url}/api/v1/repos/{repo}/issues/comments/{comment_id}/assets"

    with file_path.open("rb") as f:
        resp = requests.post(
            endpoint,
            headers={"Authorization": f"token {token}"},
            files={"attachment": (file_path.name, f)},
            timeout=60,
        )

    if not resp.ok:
        console.print(f"[red]Failed to upload {file_path.name}:[/red] {resp.text}")
        sys.exit(1)

    return resp.json()["browser_download_url"]


def build_screenshot_markdown(
    config: dict,
    pairs: list[tuple[str, str | None, str | None]],
) -> str:
    """Build markdown from pairs of (label, before_url, after_url)."""
    gitea_url = config["gitea_url"]
    has_pairs = any(before and after for _, before, after in pairs)

    if has_pairs:
        lines = ["## Before / After Screenshots", ""]
    else:
        lines = ["## Screenshots", ""]

    for label, before_url, after_url in pairs:
        lines.append(f"### {label}")

        if before_url and after_url:
            before_rel = before_url.replace(gitea_url, "")
            after_rel = after_url.replace(gitea_url, "")
            lines.extend(
                [
                    "| Before | After |",
                    "|--------|-------|",
                    f"| ![Before]({before_rel}) | ![After]({after_rel}) |",
                ],
            )
        elif after_url:
            after_rel = after_url.replace(gitea_url, "")
            lines.append(f"![{label}]({after_rel})")
        elif before_url:
            before_rel = before_url.replace(gitea_url, "")
            lines.append(f"![{label}]({before_rel})")

        lines.append("")

    return "\n".join(lines).rstrip()


def upload_screenshots_to_pr(
    config: dict,
    token: str,
    pr_number: int,
    pairs: list[ScreenshotPair],
) -> None:
    """Upload screenshot pairs to a PR as a formatted comment."""
    console.print("  Creating comment...")
    comment = api_post(
        config,
        token,
        f"issues/{pr_number}/comments",
        {"body": "Uploading screenshots..."},
    )
    comment_id = comment["id"]

    uploaded: list[tuple[str, str | None, str | None]] = []
    for pair in pairs:
        console.print(f"  Uploading {pair.label}...")
        before_url = None
        after_url = None
        if pair.before_path:
            before_url = upload_attachment(config, token, comment_id, pair.before_path)
        if pair.after_path:
            after_url = upload_attachment(config, token, comment_id, pair.after_path)
        uploaded.append((pair.label, before_url, after_url))

    console.print("  Formatting comment...")
    markdown = build_screenshot_markdown(config, uploaded)
    api_patch(config, token, f"issues/comments/{comment_id}", {"body": markdown})


# --- PR Commands ---


def cmd_pr_create(config: dict, token: str, args: argparse.Namespace) -> None:
    """Create a pull request."""
    branch = args.branch or git(["rev-parse", "--abbrev-ref", "HEAD"])
    if branch == "main":
        console.print("[red]Cannot create PR from main branch[/red]")
        sys.exit(1)

    title = args.title
    if not title:
        commits = git(["log", "main..HEAD", "--pretty=format:%s"])
        if commits:
            title = commits.split("\n")[0]
        else:
            console.print("[red]No title provided and no commits found[/red]")
            sys.exit(1)

    pairs: list[ScreenshotPair] = []
    if args.pair:
        pairs = [parse_pair(p) for p in args.pair]
        validate_paths(pairs)

    body = args.body or ""

    pr = api_post(
        config,
        token,
        "pulls",
        {
            "title": title,
            "head": branch,
            "base": args.base,
            "body": body,
        },
    )
    pr_number = pr["number"]

    console.print(f"[green]Created PR #{pr_number}:[/green] {pr['html_url']}")

    if pairs:
        console.print(f"[blue]Uploading {len(pairs)} screenshot pair(s)...[/blue]")
        upload_screenshots_to_pr(config, token, pr_number, pairs)
        console.print(f"[green]Posted {len(pairs)} pair(s)[/green]")


def cmd_pr_list(config: dict, token: str, args: argparse.Namespace) -> None:
    """List pull requests."""
    state = args.state or "open"
    prs = api_get(config, token, f"pulls?state={state}")

    if not prs:
        console.print(f"[dim]No {state} pull requests[/dim]")
        return

    for pr in prs:
        state_color = "green" if pr["state"] == "open" else "dim"
        console.print(
            f"[{state_color}]#{pr['number']}[/{state_color}] "
            f"{pr['title']} "
            f"[dim]({pr['head']['ref']} → {pr['base']['ref']})[/dim]",
        )


def cmd_pr_view(config: dict, token: str, args: argparse.Namespace) -> None:
    """View a pull request."""
    pr_number = args.number
    if not pr_number:
        branch = git(["rev-parse", "--abbrev-ref", "HEAD"])
        prs = api_get(config, token, f"pulls?state=open&head={branch}")
        if prs:
            pr_number = prs[0]["number"]
        else:
            console.print("[red]No PR number provided and no open PR for current branch[/red]")
            sys.exit(1)

    pr = api_get(config, token, f"pulls/{pr_number}")

    console.print(f"[bold]#{pr['number']}[/bold] {pr['title']}")
    console.print(f"[dim]{pr['head']['ref']} → {pr['base']['ref']}[/dim]")
    state_style = "green" if pr["state"] == "open" else "red"
    console.print(f"State: [{state_style}]{pr['state']}[/]")
    console.print(f"URL: {pr['html_url']}")

    if pr.get("body"):
        console.print(f"\n{pr['body']}")


def cmd_pr_merge(config: dict, token: str, args: argparse.Namespace) -> None:
    """Merge a pull request."""
    pr_number = args.number
    if not pr_number:
        branch = git(["rev-parse", "--abbrev-ref", "HEAD"])
        prs = api_get(config, token, f"pulls?state=open&head={branch}")
        if prs:
            pr_number = prs[0]["number"]
        else:
            console.print("[red]No PR number provided and no open PR for current branch[/red]")
            sys.exit(1)

    url = config["gitea_url"]
    repo = config["repo"]
    resp = requests.post(
        f"{url}/api/v1/repos/{repo}/pulls/{pr_number}/merge",
        headers={"Authorization": f"token {token}", "Content-Type": "application/json"},
        json={"do": args.method},
        timeout=30,
    )

    if not resp.ok:
        console.print(f"[red]Failed to merge:[/red] {resp.text}")
        sys.exit(1)

    console.print(f"[green]Merged PR #{pr_number}[/green]")


def cmd_pr_comment(config: dict, token: str, args: argparse.Namespace) -> None:
    """Add a comment with screenshots to a PR."""
    pr_number = args.number
    if not pr_number:
        branch = git(["rev-parse", "--abbrev-ref", "HEAD"])
        prs = api_get(config, token, f"pulls?state=open&head={branch}")
        if prs:
            pr_number = prs[0]["number"]
        else:
            console.print("[red]No PR number provided and no open PR for current branch[/red]")
            sys.exit(1)

    if not args.pair:
        console.print("[red]At least one --pair is required[/red]")
        sys.exit(1)

    pairs = [parse_pair(p) for p in args.pair]
    validate_paths(pairs)

    console.print(f"[blue]Uploading {len(pairs)} screenshot pair(s) to PR #{pr_number}...[/blue]")
    upload_screenshots_to_pr(config, token, pr_number, pairs)
    console.print(f"[green]Posted {len(pairs)} pair(s)[/green]")


def cmd_pr_edit(config: dict, token: str, args: argparse.Namespace) -> None:
    """Edit a pull request's title or body."""
    pr_number = args.number
    if not pr_number:
        branch = git(["rev-parse", "--abbrev-ref", "HEAD"])
        prs = api_get(config, token, f"pulls?state=open&head={branch}")
        if prs:
            pr_number = prs[0]["number"]
        else:
            console.print("[red]No PR number provided and no open PR for current branch[/red]")
            sys.exit(1)

    data: dict[str, str] = {}
    if args.title:
        data["title"] = args.title
    if args.body:
        data["body"] = args.body

    if not data:
        console.print("[red]Specify --title and/or --body to update[/red]")
        sys.exit(1)

    api_patch(config, token, f"pulls/{pr_number}", data)
    console.print(f"[green]Updated PR #{pr_number}[/green]")


# --- Main ---


def main() -> None:
    """Entry point."""
    parser = argparse.ArgumentParser(
        prog="gt",
        description="Gitea CLI tool (like gh for GitHub)",
    )
    subparsers = parser.add_subparsers(dest="command", help="Command")

    # pr command
    pr_parser = subparsers.add_parser("pr", help="Pull request commands")
    pr_subparsers = pr_parser.add_subparsers(dest="pr_command", help="PR subcommand")

    # pr create
    pr_create = pr_subparsers.add_parser("create", help="Create a pull request")
    pr_create.add_argument("-t", "--title", help="PR title (default: first commit)")
    pr_create.add_argument("-b", "--body", help="PR body/description")
    pr_create.add_argument("-B", "--base", default="main", help="Base branch")
    pr_create.add_argument("--branch", help="Head branch (default: current branch)")
    pr_create.add_argument(
        "-p",
        "--pair",
        action="append",
        metavar="LABEL:BEFORE:AFTER",
        help="Screenshot pair (can repeat)",
    )
    pr_create.set_defaults(cmd="pr_create")

    # pr list
    pr_list = pr_subparsers.add_parser("list", help="List pull requests")
    pr_list.add_argument(
        "-s",
        "--state",
        choices=["open", "closed", "all"],
        help="Filter by state",
    )
    pr_list.set_defaults(cmd="pr_list")

    # pr view
    pr_view = pr_subparsers.add_parser("view", help="View a pull request")
    pr_view.add_argument("number", type=int, nargs="?", help="PR number")
    pr_view.set_defaults(cmd="pr_view")

    # pr merge
    pr_merge = pr_subparsers.add_parser("merge", help="Merge a pull request")
    pr_merge.add_argument("number", type=int, nargs="?", help="PR number")
    pr_merge.add_argument(
        "-m",
        "--method",
        choices=["merge", "rebase", "squash"],
        default="merge",
        help="Merge method (default: merge)",
    )
    pr_merge.set_defaults(cmd="pr_merge")

    # pr comment
    pr_comment = pr_subparsers.add_parser("comment", help="Add screenshots to a PR")
    pr_comment.add_argument("number", type=int, nargs="?", help="PR number")
    pr_comment.add_argument(
        "-p",
        "--pair",
        action="append",
        metavar="LABEL:BEFORE:AFTER",
        help="Screenshot pair (can repeat, required)",
    )
    pr_comment.set_defaults(cmd="pr_comment")

    # pr edit
    pr_edit = pr_subparsers.add_parser("edit", help="Edit a pull request")
    pr_edit.add_argument("number", type=int, nargs="?", help="PR number")
    pr_edit.add_argument("-t", "--title", help="New PR title")
    pr_edit.add_argument("-b", "--body", help="New PR body")
    pr_edit.set_defaults(cmd="pr_edit")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    if args.command == "pr" and not args.pr_command:
        pr_parser.print_help()
        sys.exit(1)

    # Load config and token
    config = load_config()
    token = load_token(config)

    # Dispatch to command
    cmd = getattr(args, "cmd", None)
    if cmd == "pr_create":
        cmd_pr_create(config, token, args)
    elif cmd == "pr_list":
        cmd_pr_list(config, token, args)
    elif cmd == "pr_view":
        cmd_pr_view(config, token, args)
    elif cmd == "pr_merge":
        cmd_pr_merge(config, token, args)
    elif cmd == "pr_comment":
        cmd_pr_comment(config, token, args)
    elif cmd == "pr_edit":
        cmd_pr_edit(config, token, args)


if __name__ == "__main__":
    main()
