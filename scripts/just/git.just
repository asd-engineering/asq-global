# Git Module
# Common git workflow utilities

# ============================================================================
# PRIVATE HELPERS
# ============================================================================

# Get current git branch name (private helper)
_git-current-branch:
    @git rev-parse --abbrev-ref HEAD

# ============================================================================
# BRANCH OPERATIONS
# ============================================================================

# Push current branch to origin
git-push-current:
    #!/usr/bin/env bash
    set -euo pipefail
    BRANCH=$(git rev-parse --abbrev-ref HEAD)
    git push origin "$BRANCH"

# Push current branch with force-with-lease
git-push-force:
    #!/usr/bin/env bash
    set -euo pipefail
    BRANCH=$(git rev-parse --abbrev-ref HEAD)
    git push origin "$BRANCH" --force-with-lease

# ============================================================================
# COMMIT OPERATIONS
# ============================================================================

# Create fixup commit and autosquash rebase (requires COMMIT variable)
git-fixup COMMIT:
    git commit --fixup {{COMMIT}}
    git rebase -i --autosquash HEAD~2

# Undo last commit (keep changes staged)
git-undo-commit:
    git reset --soft HEAD~1

# Amend last commit without changing message
git-amend:
    git commit --amend --no-edit

# ============================================================================
# HOOKS
# ============================================================================

# Run pre-commit hooks on all files
git-hooks:
    pre-commit run --all-files

# Install pre-commit hooks
git-setup-hooks:
    pre-commit install
    pre-commit install -t pre-push
    @echo "✅ Pre-commit hooks installed"

# ============================================================================
# STATUS & INFO
# ============================================================================

# Show git status
git-status:
    git status

# Show current branch
git-branch:
    @just _git-current-branch

# Show recent commits
git-log NUM="10":
    git log --oneline -{{NUM}}

# ============================================================================
# HELP
# ============================================================================

# Show git commands
git-help:
    @echo "🔧 Git Commands"
    @echo "==============="
    @echo ""
    @echo "Branch Operations:"
    @echo "  just git-push-current      # Push current branch"
    @echo "  just git-push-force        # Force push with lease"
    @echo "  just git-branch            # Show current branch"
    @echo ""
    @echo "Commit Operations:"
    @echo "  just git-fixup COMMIT      # Create fixup commit and rebase"
    @echo "  just git-undo-commit       # Undo last commit (keep staged)"
    @echo "  just git-amend             # Amend last commit (no message change)"
    @echo ""
    @echo "Hooks:"
    @echo "  just git-hooks             # Run pre-commit on all files"
    @echo "  just git-setup-hooks       # Install pre-commit hooks"
    @echo ""
    @echo "Status & Info:"
    @echo "  just git-status            # Show status"
    @echo "  just git-log [NUM]         # Show recent commits (default 10)"
