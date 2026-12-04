import ast
import re
import sys
import tokenize
from pathlib import Path

import yaml

PERMITIDOS = ("#!", "# noqa", "# type:", "# pragma")
SQL = re.compile(r"""'(?:[^']|'')*'|"(?:[^"]|"")*"|(?P<comentario>--|/\*|\{#)""")


def linhas_python(caminho):
    with open(caminho, "rb") as f:
        comentarios = [
            tok.start[0]
            for tok in tokenize.tokenize(f.readline)
            if tok.type == tokenize.COMMENT and not tok.string.startswith(PERMITIDOS)
        ]
    docstrings = [
        no.lineno
        for no in ast.walk(ast.parse(Path(caminho).read_bytes()))
        if isinstance(no, ast.Expr)
        and isinstance(no.value, ast.Constant)
        and isinstance(no.value.value, str)
    ]
    return sorted(comentarios + docstrings)


def linhas_sql(caminho):
    texto = Path(caminho).read_text(encoding="utf-8")
    return [
        texto.count("\n", 0, m.start()) + 1 for m in SQL.finditer(texto) if m.group("comentario")
    ]


def linhas_yaml(caminho):
    texto = Path(caminho).read_text(encoding="utf-8")
    resto = list(texto)
    for tok in yaml.scan(texto):
        if isinstance(tok, yaml.ScalarToken):
            for i in range(tok.start_mark.index, tok.end_mark.index):
                if resto[i] != "\n":
                    resto[i] = " "
    return [n for n, linha in enumerate("".join(resto).split("\n"), 1) if "#" in linha]


LEITORES = {".py": linhas_python, ".sql": linhas_sql, ".yml": linhas_yaml, ".yaml": linhas_yaml}


def verificar(caminho):
    linhas = LEITORES[Path(caminho).suffix](caminho)
    for n in linhas:
        print(f"{caminho}:{n}: comentario proibido")
    return len(linhas)


if __name__ == "__main__":
    sys.exit(1 if sum(verificar(p) for p in sys.argv[1:]) else 0)
