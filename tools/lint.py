import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PASTAS = ["data", "pipelines", "tools"]
SUFIXOS = {".py", ".sql", ".yml", ".yaml"}


def listar_arquivos():
    saida = subprocess.check_output(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT,
        text=True,
    )
    return [a for a in saida.splitlines() if Path(a).suffix in SUFIXOS]


def main():
    arquivos = listar_arquivos()
    python = [a for a in arquivos if a.endswith(".py")]
    comandos = [
        ["-m", "ruff", "check", *PASTAS],
        ["-m", "ruff", "format", "--check", *PASTAS],
        ["-m", "pylint", *python],
        ["tools/check_no_comments.py", *arquivos],
        ["tools/check_limites.py", *arquivos],
        ["-m", "sqlfluff", "lint", "dbt_project/models", "dbt_project/tests"],
    ]
    codigos = [subprocess.call([sys.executable, *c], cwd=ROOT) for c in comandos]
    return 1 if any(codigos) else 0


if __name__ == "__main__":
    sys.exit(main())
