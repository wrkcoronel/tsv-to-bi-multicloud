import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMANDOS = [
    ["ruff", "format", "data", "pipelines", "tools"],
    ["sqlfluff", "fix", "dbt_project/models", "dbt_project/tests"],
]


def main():
    codigos = [subprocess.call([sys.executable, "-m", *c], cwd=ROOT) for c in COMANDOS]
    return 1 if any(codigos) else 0


if __name__ == "__main__":
    sys.exit(main())
