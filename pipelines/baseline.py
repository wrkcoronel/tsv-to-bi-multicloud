#!/usr/bin/env python3

import argparse
import csv
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_INPUT = ROOT / "data" / "vendas_raw.tsv"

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
NULOS = {"", "NULL"}
STATUS_VALIDOS = {"Concluído", "Cancelado", "Pendente", "Devolvido"}

ESPERADO = {
    "linhas_lidas": 200_000,
    "duplicadas_removidas": 2_000,
    "linhas_finais": 198_000,
    "valor_unitario_nulo": 3_960,
    "linhas_com_espaco": 1_980,
}


def transformar(row, stats):
    limpos = [v.strip() for v in row]
    if limpos != row:
        stats["linhas_com_espaco"] += 1
    r = dict(zip(COLUNAS, limpos))
    try:
        r["data_pedido"] = datetime.strptime(r["data_pedido"], "%Y-%m-%d %H:%M:%S")
        r["quantidade"] = int(r["quantidade"])
        r["enviado_em"] = datetime.fromisoformat(r["enviado_em"])
        vu = r["valor_unitario"]
        if vu in NULOS:
            r["valor_unitario"] = None
            r["valor_total"] = None
            stats["valor_unitario_nulo"] += 1
        else:
            r["valor_unitario"] = Decimal(vu)
            r["valor_total"] = r["quantidade"] * r["valor_unitario"]
    except (ValueError, InvalidOperation) as e:
        stats["erros_parse"] += 1
        if stats["erros_parse"] <= 5:
            print(f"  [erro parse] {e}: {row}", file=sys.stderr)
        return None
    if r["status_pedido"] not in STATUS_VALIDOS:
        stats["status_invalido"] += 1
    return r


def executar(caminho):
    stats = Counter()
    vistos = set()
    registros = []

    t0 = time.perf_counter()
    with open(caminho, encoding="utf-8", newline="") as f:
        leitor = csv.reader(f, delimiter="\t")
        header = next(leitor)
        if header != COLUNAS:
            raise SystemExit(f"Header inesperado: {header}")
        for row in leitor:
            stats["linhas_lidas"] += 1
            if len(row) != len(COLUNAS):
                stats["colunas_invalidas"] += 1
                continue
            id_venda = row[0].strip()
            if id_venda in vistos:
                stats["duplicadas_removidas"] += 1
                continue
            vistos.add(id_venda)
            r = transformar(row, stats)
            if r is not None:
                registros.append(r)
    stats["linhas_finais"] = len(registros)
    return registros, stats, time.perf_counter() - t0


def resumo(registros):
    receita_status = defaultdict(Decimal)
    receita_uf = defaultdict(Decimal)
    for r in registros:
        if r["valor_total"] is None:
            continue
        receita_status[r["status_pedido"]] += r["valor_total"]
        if r["status_pedido"] == "Concluído":
            receita_uf[r["uf"]] += r["valor_total"]
    datas = [r["data_pedido"] for r in registros]
    return receita_status, receita_uf, min(datas), max(datas)


def salvar(registros, caminho):
    cols = COLUNAS + ["valor_total"]
    with open(caminho, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(cols)
        for r in registros:
            w.writerow(["" if r[c] is None else r[c] for c in cols])


def main():
    ap = argparse.ArgumentParser(description="Baseline local do pipeline de vendas.")
    ap.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    ap.add_argument("--output", type=Path, help="grava o resultado transformado em TSV")
    args = ap.parse_args()

    print(f"Lendo {args.input}")
    registros, stats, elapsed = executar(args.input)
    receita_status, receita_uf, dmin, dmax = resumo(registros)

    print(f"\nTempo de leitura+transformacao: {elapsed:.2f} s")
    print(f"Periodo: {dmin} -> {dmax}")
    print("\nContadores:")
    for k in [
        "linhas_lidas",
        "duplicadas_removidas",
        "linhas_finais",
        "valor_unitario_nulo",
        "linhas_com_espaco",
        "erros_parse",
        "colunas_invalidas",
        "status_invalido",
    ]:
        print(f"  {k:<22} {stats[k]:>10,}")

    print("\nReceita por status (R$):")
    for s, v in sorted(receita_status.items(), key=lambda x: -x[1]):
        print(f"  {s:<12} {v:>18,.2f}")
    print("\nTop 5 UF por receita concluida (R$):")
    for uf, v in sorted(receita_uf.items(), key=lambda x: -x[1])[:5]:
        print(f"  {uf}  {v:>18,.2f}")

    if args.output:
        salvar(registros, args.output)
        print(f"\nResultado gravado em {args.output}")

    falhas = [
        f"{k}: esperado {v:,}, obtido {stats[k]:,}" for k, v in ESPERADO.items() if stats[k] != v
    ]
    falhas += [
        f"{k}: {stats[k]:,}"
        for k in ("erros_parse", "colunas_invalidas", "status_invalido")
        if stats[k]
    ]
    if falhas:
        print("\nVALIDACAO FALHOU:")
        for f in falhas:
            print(f"  - {f}")
        sys.exit(1)
    print("\nVALIDACAO OK")


if __name__ == "__main__":
    main()
