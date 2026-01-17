# Agent Setup Instructions

This file contains instructions for AI agents helping to set up a new project from the agent-starter template.

## Overview

You are helping set up a new project. The template provides:
- Beads issue tracking
- Claude Code hooks for workflow enforcement
- Git hooks for beads sync

## Setup Steps

### 1. Get Project Name

Ask the user for their project name if not already provided. The name should:
- Start with a letter
- Contain only letters, numbers, hyphens, underscores
- Be descriptive but concise (e.g., `my-api`, `web_dashboard`)

### 2. Run Setup Script

```bash
./setup.sh <project-name>
```

This will:
- Initialize beads with the project prefix
- Configure git hooks
- Set up the beads merge driver
- Create a welcome issue

### 3. Verify Setup

```bash
# Should show the welcome issue
bd list

# Should show hooks configured
git config core.hooksPath
```

### 4. Configure Remote (Optional)

If the user wants to push to a new repository:

```bash
# Create repo on GitHub
gh repo create <project-name> --private --source=. --push

# Or manually
git remote add origin git@github.com:USER/<project-name>.git
git push -u origin main
```

### 5. First Issue Workflow

Demonstrate the workflow by claiming and closing the welcome issue:

```bash
# List issues
bd list

# Claim the welcome issue
bd update <welcome-issue-id> --status in_progress

# Mark acceptance criteria
# (In practice, user would verify each item)

# Close it
bd close <welcome-issue-id>
```

## Troubleshooting

### "bd: command not found"

Beads is not installed. Direct user to:
```bash
curl -sSL https://raw.githubusercontent.com/steveyegge/beads/main/scripts/install.sh | bash
```

### Hooks not working

Check that hooksPath is configured:
```bash
git config core.hooksPath
# Should output: .githooks
```

If not set:
```bash
git config core.hooksPath .githooks
```

### Permission denied on hooks

Make hooks executable:
```bash
chmod +x .githooks/*
```

## Post-Setup

After setup is complete:
1. Delete or archive `SETUP_AGENT.md` (it's only needed once)
2. Read `AGENTS.md` for ongoing workflow instructions
3. Start creating real issues for the project

## Notes for the Agent

- The hooks in this template enforce strict workflow (must have active issue before editing)
- This is intentional - it keeps work tracked and prevents forgotten context
- If the user finds it too strict, rules can be disabled in `.claude/hooks/agent_rules.yaml`
