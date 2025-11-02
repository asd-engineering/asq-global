# Locales Module
# Commands for managing translation files with Phrase

_loc_root := justfile_directory()
_loc_dir := _loc_root + "/packages/locales"

# Phrase project ID for ASQ Global
_phrase_project_id := "1829a04a4f4f95914a14aab3d0f32a74"

# ============================================================================
# PHRASE TRANSLATION MANAGEMENT
# ============================================================================

# Pull translations from Phrase
locales-pull:
    cd "{{_loc_dir}}" && phrase pull

# Push translations to Phrase
locales-push:
    cd "{{_loc_dir}}" && phrase push

# Sync translations (push then pull)
locales-sync: locales-push locales-pull

# List all tags in Phrase project
locales-tag-list:
    cd "{{_loc_dir}}" && phrase tags list {{_phrase_project_id}}

# ============================================================================
# UTILITIES
# ============================================================================

# Run locales corrector script to fix translation issues
locales-fix:
    cd "{{_loc_dir}}" && python scripts/corrector.py

# ============================================================================
# HELP
# ============================================================================

# Show locales commands
locales-help:
    @echo "🌍 Locales Commands"
    @echo "==================="
    @echo ""
    @echo "Phrase Translation Management:"
    @echo "  just locales-pull       # Pull translations from Phrase"
    @echo "  just locales-push       # Push translations to Phrase"
    @echo "  just locales-sync       # Push then pull (full sync)"
    @echo "  just locales-tag-list   # List all Phrase tags"
    @echo ""
    @echo "Utilities:"
    @echo "  just locales-fix        # Run corrector script"
    @echo ""
    @echo "Requirements:"
    @echo "  - phrase CLI must be installed (https://phrase.com/cli)"
    @echo "  - Phrase credentials must be configured"
