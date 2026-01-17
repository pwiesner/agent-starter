# Issue Tracking with Beads

This project uses **bd** (beads) for issue tracking. Issues are stored in `.beads/` and committed to git.

## Quick Reference

```bash
bd ready                 # Find unblocked work
bd list                  # List all open issues
bd show <id>             # View issue details
bd close <id>            # Close when done
```

## Creating Issues

**Always use structured fields**:

```bash
bd create "Add Caddy reverse proxy config" \
  --description "Set up Caddy to route .test domains to local services" \
  --acceptance "- [ ] Caddyfile created
- [ ] Services accessible via .test domains"
```

## Workflow

1. `bd list` - Find work
2. `bd update <id> --status=in_progress` - Claim before starting
3. Do the work
4. `bd close <id>` - Close when done
5. `bd sync --no-pull` - Commit and push JSONL changes

**Beads UI**: Run `npx beads-ui start` then visit http://127.0.0.1:3000/#/board
