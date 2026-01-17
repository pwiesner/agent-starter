# Commit Workflow

## Commit Per Issue

**IMPORTANT**: Commit after completing each issue, not in batches.

## Commit Message Format

```bash
git add <files> .beads/
git commit -m "$(cat <<'EOF'
feat: Brief description

- Bullet points of what changed
- Another change

Closes: <issue-id>

EOF
)"
```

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

## Branch Workflow (Optional)

For projects that use PRs instead of direct commits:

```bash
# 1. Start from main
git checkout main
git pull origin main

# 2. Create feature branch (use bead ID)
git checkout -b <issue-id>-short-description

# 3. Do work, commit to branch
git add <files> .beads/
git commit -m "feat: Description (Closes: <issue-id>)"

# 4. Push branch
git push -u origin HEAD

# 5. Create PR
gh pr create --title "Title" --body "Description"

# 6. After PR is merged, sync local main
git checkout main && git pull origin main
```

## Pre-commit Checks

The beads pre-commit hook automatically:
1. Flushes pending issue changes to `.beads/issues.jsonl`
2. Stages the JSONL if modified

Language-specific checks (linting, tests) can be added via `.githooks/pre-commit`.
