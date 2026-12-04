import sys
from pathlib import Path

MAX_LINHAS = 300
MAX_COLUNAS = 100


def verificar(caminho):
    linhas = Path(caminho).read_text(encoding="utf-8").splitlines()
    erros = [
        f"{caminho}:{n}: {len(linha)} colunas (maximo {MAX_COLUNAS})"
        for n, linha in enumerate(linhas, 1)
        if len(linha) > MAX_COLUNAS
    ]
    if len(linhas) > MAX_LINHAS:
        erros.append(f"{caminho}: {len(linhas)} linhas (maximo {MAX_LINHAS})")
    for erro in erros:
        print(erro)
    return len(erros)


if __name__ == "__main__":
    sys.exit(1 if sum(verificar(p) for p in sys.argv[1:]) else 0)
