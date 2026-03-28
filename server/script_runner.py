"""
Deskbot Script Runner — executes tool scripts as subprocesses from project root.
All scripts must print JSON to stdout.
"""
import json
import logging
import subprocess
from pathlib import Path

log = logging.getLogger("deskbot.runner")

# Always run scripts from the project root so relative paths work
BASE_DIR = Path(__file__).parent.parent


def run_script(command: str) -> dict:
    """Run a shell command from project root, return parsed JSON output."""
    log.info(f"  RUN: {command}")
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=30,
            cwd=str(BASE_DIR),
        )
        if result.returncode != 0:
            err = result.stderr.strip() or "non-zero exit"
            log.warning(f"  ERR: {err}")
            return {"error": err}
        output = result.stdout.strip()
        if not output:
            return {"error": "script produced no output"}
        return json.loads(output)
    except subprocess.TimeoutExpired:
        return {"error": "script timed out after 30s"}
    except json.JSONDecodeError as e:
        return {"error": f"JSON parse failed: {e}"}
    except Exception as e:
        return {"error": str(e)}
