#!/usr/bin/env python3

import argparse
import csv
import os
import time

import mssql_python

TABELA = "raw.vendas_raw"
LARGURA = 200


def ler_argumentos():
    ap = argparse.ArgumentParser(description="Carrega um TSV na tabela raw do Azure SQL.")
    ap.add_argument("arquivo")
    ap.add_argument("--servidor", default=os.environ.get("AZURE_SQL_SERVER"))
    ap.add_argument("--banco", default="vendas")
    ap.add_argument("--substituir", action="store_true", help="recria a tabela antes de carregar")
    args = ap.parse_args()
    if not args.servidor:
        ap.error("informe --servidor ou AZURE_SQL_SERVER")
    return args


def conectar(servidor, banco):
    return mssql_python.connect(
        f"Server=tcp:{servidor},1433;Database={banco};Encrypt=yes;"
        "Authentication=ActiveDirectoryDefault;",
        autocommit=True,
        timeout=120,
    )


def preparar(cursor, colunas, substituir):
    cursor.execute("if schema_id('raw') is null exec('create schema raw')")
    if substituir:
        cursor.execute(f"drop table if exists {TABELA}")
    definicao = ", ".join(f"[{c}] nvarchar({LARGURA}) null" for c in colunas)
    cursor.execute(f"if object_id('{TABELA}') is null create table {TABELA} ({definicao})")


def main():
    args = ler_argumentos()
    with open(args.arquivo, encoding="utf-8", newline="") as f:
        leitor = csv.reader(f, delimiter="\t")
        colunas = next(leitor)
        conexao = conectar(args.servidor, args.banco)
        cursor = conexao.cursor()
        preparar(cursor, colunas, args.substituir)
        t = time.perf_counter()
        resultado = cursor.bulkcopy(
            TABELA,
            (tuple(linha) for linha in leitor),
            batch_size=20_000,
            timeout=1800,
            table_lock=True,
        )
        segundos = time.perf_counter() - t
    conexao.close()
    print(f"Linhas: {resultado['rows_copied']:,}")
    print(f"Tempo de carga: {segundos:.1f} s")


if __name__ == "__main__":
    main()
