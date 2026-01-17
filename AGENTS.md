# Agent Instructions

This project uses **bd** (beads) for issue tracking. Run `bd onboard` to get started.

## Quick Reference

```bash
bd ready              # Find available work
bd show <id>          # View issue details
bd update <id> --status in_progress  # Claim work
bd close <id>         # Complete work
bd sync               # Sync with git
```

## Before You Edit

**You must have an active issue before editing any files.** The hooks will block you otherwise.

```bash
# Option 1: Claim existing work
bd ready
bd update <id> --status in_progress

# Option 2: Create new work
bd create "Title" \
  --description "What and why" \
  --acceptance "- [ ] Done when..."
bd update <id> --status in_progress
```

## Creating Issues

**Always include description and acceptance criteria:**

```bash
bd create "Add user authentication" \
  --description "Implement login/logout flow using JWT tokens" \
  --acceptance "- [ ] Login endpoint works
- [ ] Logout clears token
- [ ] Protected routes require auth"
```

The hooks enforce this - `bd create` without these fields will be blocked.

## Landing the Plane (Session Completion)

**When ending a work session**, you MUST complete ALL steps below. Work is NOT complete until `git push` succeeds.

**MANDATORY WORKFLOW:**

1. **File issues for remaining work** - Create issues for anything that needs follow-up
2. **Run quality gates** (if code changed) - Tests, linters, builds
3. **Update issue status** - Close finished work, update in-progress items
4. **PUSH TO REMOTE** - This is MANDATORY:
   ```bash
   git pull --rebase
   bd sync
   git push
   git status  # MUST show "up to date with origin"
   ```
5. **Clean up** - Clear stashes, prune remote branches
6. **Verify** - All changes committed AND pushed
7. **Hand off** - Provide context for next session

**CRITICAL RULES:**
- Work is NOT complete until `git push` succeeds
- NEVER stop before pushing - that leaves work stranded locally
- NEVER say "ready to push when you are" - YOU must push
- If push fails, resolve and retry until it succeeds

## Additional Resources

- `.agents/beads.md` - Beads quick reference
- `.beads/README.md` - Beads overview
- `README.md` - Project documentation for humans
