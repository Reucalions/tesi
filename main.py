# Minimal entry point for running the project with python main.py.
# CLI logic lives in the package, allowing this script, the installed command,
# and tests to share the same main function.
from thesis_agents.main import main

# Execute only when this file is run directly, not when another module imports it.
# SystemExit converts main's return value into a shell exit code.
if __name__ == "__main__":
    raise SystemExit(main())
