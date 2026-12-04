"""Which changed files ship to users."""
import re

# Test files mirror the app layout (__tests__/pages/..., spec/controllers/...) but ship nothing.
# Plain names (test/, spec/) only at the repo root, so a real route such as pages/test/ still counts.
TEST_FILE = re.compile(
    r"(?:^|/)(?:__tests__|__mocks__)/"
    r"|^(?:tests?|spec|e2e|cypress|playwright)/"
    r"|\.(?:test|spec|stories)\.[^/]+$"
)
# Rails migrations: what redeploying the previous version does not undo.
MIGRATION_DIR = "db/migrate/"


def is_test(path):
    return bool(TEST_FILE.search(path))


def is_migration(path):
    return path.startswith(MIGRATION_DIR)
