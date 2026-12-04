#!/usr/bin/env python3

import argparse
import csv
import os
import time
import uuid
from datetime import date

import numpy as np
from catalogo import CATEGORIAS, MARCAS, UFS
from faker import Faker

SEED = 42
N_TOTAL = 200_000
DUP_PCT = 0.01
NULL_PCT = 0.02
SPACE_PCT = 0.01
N_CLIENTES = 5_000
N_PRODUTOS = 500
START_DATE = date(2024, 12, 1)
END_DATE = date(2025, 11, 30)
BLACK_FRIDAY = date(2025, 11, 28)
ENVIADO_EM = "2025-12-01 00:00:00"
PASTA = os.path.dirname(os.path.abspath(__file__))

STATUS = ["Concluído", "Cancelado", "Pendente", "Devolvido"]
STATUS_P = [0.72, 0.08, 0.12, 0.08]
COLUNAS = [
    "id_venda",
    "data_pedido",
    "cliente_nome",
    "cliente_email",
    "cidade",
    "uf",
    "categoria",
    "produto_nome",
    "quantidade",
    "valor_unitario",
    "status_pedido",
    "enviado_em",
]
TEXT_COLS = [2, 3, 4, 5, 6, 7, 10]


def build_pools(fake, rng):
    clientes = []
    for _ in range(N_CLIENTES):
        nome = fake.name()
        clientes.append((nome, fake.email()))

    cats = list(CATEGORIAS)
    produtos = []
    for i in range(N_PRODUTOS):
        cat = cats[i % len(cats)]
        bases, pmin, pmax = CATEGORIAS[cat]
        nome = f"{bases[rng.integers(len(bases))]} {MARCAS[rng.integers(len(MARCAS))]} {i:03d}"
        preco = round(float(np.exp(rng.uniform(np.log(pmin), np.log(pmax)))), 2)
        produtos.append((nome, cat, preco))
    return clientes, produtos


def gerar_datas(rng, n):
    dias = np.arange(np.datetime64(START_DATE), np.datetime64(END_DATE) + np.timedelta64(1, "D"))
    w = np.ones(len(dias))
    meses = dias.astype("datetime64[M]").astype(int) % 12 + 1
    w[meses == 11] = 2.2
    w[meses == 12] = 1.3
    w[dias == np.datetime64(BLACK_FRIDAY)] = 12.0
    w[
        (dias >= np.datetime64(BLACK_FRIDAY) - np.timedelta64(3, "D"))
        & (dias < np.datetime64(BLACK_FRIDAY))
    ] *= 2.0
    w /= w.sum()
    d = rng.choice(dias, size=n, p=w).astype("datetime64[s]")
    secs = rng.integers(0, 86400, size=n).astype("timedelta64[s]")
    ts = np.sort(d + secs)
    return np.char.replace(ts.astype(str), "T", " ").tolist()


def montar_base(fake, rng):
    clientes, produtos = build_pools(fake, rng)
    ufs = list(UFS)
    p_uf = np.array([UFS[u][0] for u in ufs])
    p_uf /= p_uf.sum()
    cli_uf = rng.choice(len(ufs), size=N_CLIENTES, p=p_uf)
    cli_cidade = [UFS[ufs[i]][1][rng.integers(len(UFS[ufs[i]][1]))] for i in cli_uf]
    return clientes, produtos, ufs, cli_uf, cli_cidade


def gerar_bloco(rng, base):
    clientes, produtos, ufs, cli_uf, cli_cidade = base
    n_dup = int(N_TOTAL * DUP_PCT)
    n = N_TOTAL - n_dup

    ci = rng.integers(0, N_CLIENTES, size=n)
    pi = rng.integers(0, N_PRODUTOS, size=n)
    qtd = rng.choice(
        np.arange(1, 11), size=n, p=np.array([30, 22, 15, 10, 7, 5, 4, 3, 2, 2]) / 100
    ).tolist()
    preco_base = np.array([p[2] for p in produtos])[pi]
    valor = np.round(preco_base * rng.uniform(0.9, 1.1, size=n), 2)
    status = rng.choice(STATUS, size=n, p=STATUS_P).tolist()
    datas = gerar_datas(rng, n)

    hi = rng.integers(0, 2**63, size=n, dtype=np.int64).tolist()
    lo = rng.integers(0, 2**63, size=n, dtype=np.int64).tolist()
    ids = [str(uuid.UUID(int=(h << 64) | l, version=4)) for h, l in zip(hi, lo)]

    valor_s = [f"{v:.2f}" for v in valor.tolist()]
    idx_null = rng.choice(n, size=int(n * NULL_PCT), replace=False)
    for k, i in enumerate(idx_null.tolist()):
        valor_s[i] = "" if k % 2 == 0 else "NULL"

    ci_l, pi_l = ci.tolist(), pi.tolist()
    rows = [
        [
            ids[i],
            datas[i],
            clientes[c][0],
            clientes[c][1],
            cli_cidade[c],
            ufs[cli_uf[c]],
            produtos[p][1],
            produtos[p][0],
            qtd[i],
            valor_s[i],
            status[i],
            ENVIADO_EM,
        ]
        for i, (c, p) in enumerate(zip(ci_l, pi_l))
    ]

    idx_sp = rng.choice(n, size=int(n * SPACE_PCT), replace=False).tolist()
    cols_sp = rng.choice(TEXT_COLS, size=len(idx_sp)).tolist()
    for i, c in zip(idx_sp, cols_sp):
        rows[i][c] = f"  {rows[i][c]}  "

    idx_dup = rng.choice(n, size=n_dup, replace=False)
    pos = np.sort(rng.integers(0, n + 1, size=n_dup))
    rows_final = np.insert(
        np.array(rows, dtype=object),
        pos,
        np.array([rows[i] for i in idx_dup.tolist()], dtype=object),
        axis=0,
    ).tolist()
    assert len(rows_final) == N_TOTAL
    return rows_final


def ler_argumentos():
    ap = argparse.ArgumentParser(description="Gera o TSV de vendas sinteticas.")
    ap.add_argument("--escala", type=int, default=1, help="blocos de 200 mil linhas")
    args = ap.parse_args()
    pasta = PASTA if args.escala == 1 else os.path.join(PASTA, "escala")
    os.makedirs(pasta, exist_ok=True)
    return args.escala, os.path.join(pasta, "vendas_raw.tsv")


def main():
    escala, saida = ler_argumentos()
    t0 = time.perf_counter()
    Faker.seed(SEED)
    fake = Faker("pt_BR")
    rng = np.random.default_rng(SEED)
    np.random.seed(SEED)
    base = montar_base(fake, rng)

    with open(saida, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", quoting=csv.QUOTE_MINIMAL, lineterminator="\n")
        w.writerow(COLUNAS)
        for bloco in range(escala):
            if bloco:
                rng = np.random.default_rng(SEED + bloco)
            w.writerows(gerar_bloco(rng, base))

    elapsed = time.perf_counter() - t0
    size_mb = os.path.getsize(saida) / (1024 * 1024)
    print(f"Arquivo: {saida}")
    print(f"Linhas: {N_TOTAL * escala:,}")
    print(f"Tamanho: {size_mb:.2f} MiB")
    print(f"Tempo total: {elapsed:.2f} s")


if __name__ == "__main__":
    main()
