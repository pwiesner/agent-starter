#!/bin/bash
#
# agent-starter setup script
#
# Usage: ./setup.sh <project-name>
#
# This script initializes a new project from the agent-starter template.
# It sets up beads issue tracking, git hooks, Gitea integration, and
# creates a welcome issue.

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

info() { echo -e "${GREEN}[INFO]${NC} $1"; }
warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }
error() { echo -e "${RED}[ERROR]${NC} $1"; exit 1; }
prompt() { echo -e "${BLUE}[?]${NC} $1"; }

# Get project name from argument or prompt
PROJECT_NAME="${1:-}"
if [ -z "$PROJECT_NAME" ]; then
    prompt "Enter project name:"
    read -r PROJECT_NAME
fi

if [ -z "$PROJECT_NAME" ]; then
    error "Project name is required"
fi

# Validate project name (alphanumeric, hyphens, underscores)
if ! [[ "$PROJECT_NAME" =~ ^[a-zA-Z][a-zA-Z0-9_-]*$ ]]; then
    error "Project name must start with a letter and contain only letters, numbers, hyphens, and underscores"
fi

info "Setting up project: $PROJECT_NAME"

# Check for required tools
if ! command -v bd &> /dev/null; then
    error "bd (beads) is required but not installed. Install from: https://github.com/steveyegge/beads"
fi

if ! command -v git &> /dev/null; then
    error "git is required but not installed"
fi

# Verify we're in a git repo
if ! git rev-parse --git-dir &> /dev/null; then
    error "Not in a git repository"
fi

# --- Ask about project features ---

echo ""
prompt "Does this project have a UI? (for screenshot support in PRs) [y/N]:"
read -r HAS_UI
HAS_UI=$(echo "$HAS_UI" | tr '[:upper:]' '[:lower:]')
if [[ "$HAS_UI" == "y" || "$HAS_UI" == "yes" ]]; then
    HAS_UI="yes"
else
    HAS_UI="no"
fi

# --- Gitea configuration ---

echo ""
prompt "Gitea URL [http://localhost:3030]:"
read -r GITEA_URL
GITEA_URL="${GITEA_URL:-http://localhost:3030}"

prompt "Gitea repo (e.g., pwiesner/$PROJECT_NAME) [pwiesner/$PROJECT_NAME]:"
read -r GITEA_REPO
GITEA_REPO="${GITEA_REPO:-pwiesner/$PROJECT_NAME}"

prompt "Gitea token file [~/tools/gitea/agent_token_full]:"
read -r TOKEN_FILE
TOKEN_FILE="${TOKEN_FILE:-~/tools/gitea/agent_token_full}"

# --- Initialize beads ---

echo ""
if [ -f ".beads/metadata.json" ] && bd list &> /dev/null; then
    warn "Beads already initialized. Skipping bd init."
else
    info "Initializing beads with prefix: $PROJECT_NAME"
    bd init --prefix "$PROJECT_NAME"
fi

# --- Configure git hooks ---

info "Configuring git hooks..."
if [ -d ".githooks" ]; then
    git config core.hooksPath .githooks
    info "Git hooks configured to use .githooks/"
else
    warn ".githooks directory not found, skipping hooks configuration"
fi

# --- Configure beads merge driver ---

info "Configuring beads merge driver..."
git config merge.beads.name "Beads JSONL merge driver"
git config merge.beads.driver "bd merge %O %A %B"

# --- Create .gt.yaml ---

info "Creating Gitea configuration (.gt.yaml)..."
cat > .gt.yaml << EOF
# Gitea CLI configuration
# Used by scripts/gt.py

gitea_url: "$GITEA_URL"
repo: "$GITEA_REPO"
token_file: "$TOKEN_FILE"
EOF

# --- Generate commits.md based on UI choice ---

info "Generating commit workflow documentation..."

if [ "$HAS_UI" = "yes" ]; then
    # Full commits.md with screenshot support
    cat > .agents/commits.md << 'EOF'
# Commit Workflow

## NEVER Commit Directly to Main

All work goes through pull requests. Direct commits to `main` are blocked.

## Branch Workflow

```bash
# 1. Start from main
git checkout main
git pull origin main

# 2. Create feature branch (use bead ID)
git checkout -b <issue-id>-short-description

# 3. Do work, commit to branch (do NOT close bead yet)
git add <files> .beads/
git commit -m "feat: Description (Closes: <issue-id>)"

# 4. Push branch to Gitea
git push -u origin HEAD

# 5. Create PR via gt CLI
gt pr create -t "Title" -b "Body"

# For UI changes, include before/after screenshots:
gt pr create -t "Title" -p "Desktop:before.png:after.png"

# Or add screenshots to existing PR:
gt pr comment -p "Mobile:before.png:after.png"

# 6. Reviewer merges PR via Gitea UI

# 7. After PR is merged, close the bead
bd close <issue-id>

# 8. Sync local main
git checkout main && git pull origin main
```

## Commit Per Issue

**IMPORTANT**: Commit after completing each issue, not in batches.

## Commit Message Format

```bash
git add <files> .beads/
git commit -m "$(cat <<'COMMIT_EOF'
feat: Brief description

- Bullet points of what changed
- Another change

Closes: <issue-id>

COMMIT_EOF
)"
```

## Pre-commit Checks

Commits automatically run:
1. Beads flush (syncs issues to JSONL)

Language-specific checks (linting, tests) can be added via `.githooks/pre-commit`.

## Prefixes

- `feat:` - New feature
- `fix:` - Bug fix
- `chore:` - Maintenance, config
- `refactor:` - Code restructuring
- `docs:` - Documentation only
- `test:` - Adding tests

## Always Include

- `.beads/` directory (issue tracking state)
- `Closes: <issue-id>` for completed issues

## Screenshot Guidelines

For UI changes, always include before/after screenshots:

```bash
# Single viewport
gt pr create -t "Fix button alignment" -p "Desktop:before.png:after.png"

# Multiple viewports
gt pr create -t "Responsive fixes" \
  -p "Desktop:desktop-before.png:desktop-after.png" \
  -p "Mobile:mobile-before.png:mobile-after.png"

# Add to existing PR
gt pr comment -p "Tablet:tablet-before.png:tablet-after.png"
```
EOF
else
    # Minimal commits.md without screenshot support
    cat > .agents/commits.md << 'EOF'
# Commit Workflow

## NEVER Commit Directly to Main

All work goes through pull requests. Direct commits to `main` are blocked.

## Branch Workflow

```bash
# 1. Start from main
git checkout main
git pull origin main

# 2. Create feature branch (use bead ID)
git checkout -b <issue-id>-short-description

# 3. Do work, commit to branch (do NOT close bead yet)
git add <files> .beads/
git commit -m "feat: Description (Closes: <issue-id>)"

# 4. Push branch to Gitea
git push -u origin HEAD

# 5. Create PR via gt CLI
gt pr create -t "Title" -b "Body"

# 6. Reviewer merges PR via Gitea UI

# 7. After PR is merged, close the bead
bd close <issue-id>

# 8. Sync local main
git checkout main && git pull origin main
```

## Commit Per Issue

**IMPORTANT**: Commit after completing each issue, not in batches.

## Commit Message Format

```bash
git add <files> .beads/
git commit -m "$(cat <<'COMMIT_EOF'
feat: Brief description

- Bullet points of what changed
- Another change

Closes: <issue-id>

COMMIT_EOF
)"
```

## Pre-commit Checks

Commits automatically run:
1. Beads flush (syncs issues to JSONL)

Language-specific checks (linting, tests) can be added via `.githooks/pre-commit`.

## Prefixes

- `feat:` - New feature
- `fix:` - Bug fix
- `chore:` - Maintenance, config
- `refactor:` - Code restructuring
- `docs:` - Documentation only
- `test:` - Adding tests

## Always Include

- `.beads/` directory (issue tracking state)
- `Closes: <issue-id>` for completed issues
EOF
fi

# --- Remove template remote ---

if git remote get-url origin &> /dev/null; then
    TEMPLATE_REMOTE=$(git remote get-url origin)
    if [[ "$TEMPLATE_REMOTE" == *"agent-starter"* ]]; then
        info "Removing template remote..."
        git remote remove origin
        info "Add your own remote with: git remote add origin <your-repo-url>"
    fi
fi

# --- Create welcome issue ---

info "Creating welcome issue..."
bd create "Project setup complete" \
    --description "The $PROJECT_NAME project has been initialized from agent-starter template. This issue verifies the setup is working." \
    --acceptance "- [ ] Beads CLI working (bd list shows this issue)
- [ ] Git hooks configured (git config core.hooksPath shows .githooks)
- [ ] Gitea config created (.gt.yaml exists)
- [ ] Ready to start development"

# --- Summary ---

echo ""
info "Setup complete!"
echo ""
echo "Configuration:"
echo "  Project:    $PROJECT_NAME"
echo "  Gitea:      $GITEA_URL"
echo "  Repo:       $GITEA_REPO"
echo "  UI support: $HAS_UI"
echo ""
echo "Next steps:"
echo "  1. Run 'bd list' to see your first issue"
echo "  2. Run 'bd update <issue-id> --status in_progress' to claim it"
echo "  3. Add your remote: git remote add origin git@gitea:$GITEA_REPO.git"
echo "  4. Start building!"
echo ""
echo "For AI agents: See AGENTS.md for workflow instructions"
echo "For humans: See README.md for documentation"
