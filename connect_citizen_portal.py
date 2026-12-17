
from pathlib import Path
import sys
import py_compile

BASE = Path(__file__).resolve().parent
APP = BASE / "app.py"
PORTAL = BASE / "citizen_portal.py"
BACKUP = BASE / "app_backup_before_portal_modules.py"

if not APP.exists() or not PORTAL.exists():
    sys.exit("ERROR: app.py or citizen_portal.py not found.")

source = APP.read_text(encoding="utf-8")

if "render_citizen_portal" in source:
    sys.exit("Citizen Portal modules already connected.")

# Add portal import
portal_import = """
from citizen_portal import render_citizen_portal
"""

if "from citizen_portal import" not in source:
    anchor = "from citizen_auth import"

    if anchor not in source:
        sys.exit("Citizen authentication import not found.")

    # Insert before the existing citizen_auth import
    pos = source.index(anchor)
    source = source[:pos] + portal_import + "\n" + source[pos:]

# Find the old Citizen dashboard section
start_marker = "# SECURELAND_CITIZEN_PORTAL_INTEGRATED"
end_marker = "# Citizen login and registration screen"

if source.count(start_marker) != 1:
    sys.exit("Citizen dashboard marker not found exactly once.")

if source.count(end_marker) != 1:
    sys.exit("Citizen login section marker not found exactly once.")

start = source.index(start_marker)
end = source.index(end_marker, start)

replacement = '''# SECURELAND_CITIZEN_PORTAL_INTEGRATED

# Individual Citizen Dashboard: all eight modules
if st.session_state.get("citizen_logged_in", False):
    render_citizen_portal(
        user_id=st.session_state.get("citizen_user_id"),
        username=st.session_state.get("citizen_username", ""),
        display_name=st.session_state.get("citizen_display_name", "Citizen")
    )
    st.stop()


'''

source = source[:start] + replacement + source[end:]

# Create backup before modifying app.py
if not BACKUP.exists():
    BACKUP.write_text(
        APP.read_text(encoding="utf-8"),
        encoding="utf-8"
    )

# Validate the complete updated app.py first
TEMP = BASE / "app_portal_test.py"
TEMP.write_text(source, encoding="utf-8")

try:
    py_compile.compile(str(TEMP), doraise=True)
except Exception as exc:
    TEMP.unlink(missing_ok=True)
    sys.exit("SYNTAX ERROR: Original app.py unchanged.\n" + str(exc))

APP.write_text(source, encoding="utf-8")
TEMP.unlink(missing_ok=True)

print("SUCCESS: All 8 Citizen Dashboard modules connected.")
print("Government modules preserved.")
print("Database tables preserved.")
print("Backup:", BACKUP.name)
