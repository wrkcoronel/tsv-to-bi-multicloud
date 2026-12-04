#!/usr/bin/env python3

import argparse
import csv
import json
import os
import time
from pathlib import Path

import mssql_python

ROOT = Path(__file__).resolve().parent.parent
COLUNAS = [c["name"] for c in json.loads((ROOT / "data" / "colunas.json").read_text("utf-8"))]
TABELA = "raw.vendas_raw"
CARGA = "raw.vendas_raw_carga"
LARGURA = 200


def ler_argumentos():
    ap = argparse.ArgumentParser(description="Carrega um TSV na tabela raw do Azure SQL.")
    ap.add_argument("arquivo")
    ap.add_argument("--servidor", default=os.environ.get("AZURE_SQL_SERVER"))
    ap.add_argument("--banco", default="vendas")
    ap.add_argument("--substituir", action="store_true", help="troca todo o conteudo da tabela")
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


def criar_tabela(cursor, nome):
    definicao = ", ".join(f"[{c}] nvarchar({LARGURA}) null" for c in COLUNAS)
    cursor.execute(
        f"create table {nome} ({definicao}, arquivo_origem nvarchar(260) not null, "
        "carregado_em datetime2(6) not null default sysutcdatetime())"
    )


def conferir_tabela(cursor, substituir):
    cursor.execute(
        "select c.name from sys.columns as c where c.object_id = object_id(?) order by column_id",
        (TABELA,),
    )
    existentes = [linha[0] for linha in cursor.fetchall()]
    esperadas = COLUNAS + ["arquivo_origem", "carregado_em"]
    if existentes and existentes != esperadas and not substituir:
        raise SystemExit(f"Tabela {TABELA} com colunas diferentes do contrato: {existentes}")
    return bool(existentes)


def publicar(cursor, existe, substituir):
    nomes = ", ".join(f"[{c}]" for c in COLUNAS + ["arquivo_origem", "carregado_em"])
    if substituir or not existe:
        passos = f"drop table if exists {TABELA}; exec sp_rename '{CARGA}', 'vendas_raw';"
    else:
        passos = f"insert into {TABELA} ({nomes}) select {nomes} from {CARGA}; drop table {CARGA};"
    horario = (
        f"declare @agora datetime2(6) = sysutcdatetime(); update {CARGA} set carregado_em = @agora;"
    )
    cursor.execute(f"set xact_abort on; begin transaction; {horario} {passos} commit;")


def main():
    args = ler_argumentos()
    with open(args.arquivo, encoding="utf-8", newline="") as f:
        leitor = csv.reader(f, delimiter="\t")
        cabecalho = next(leitor)
        if cabecalho != COLUNAS:
            raise SystemExit(f"Cabecalho diferente do contrato: {cabecalho}")
        conexao = conectar(args.servidor, args.banco)
        cursor = conexao.cursor()
        cursor.execute("if schema_id('raw') is null exec('create schema raw')")
        existe = conferir_tabela(cursor, args.substituir)
        cursor.execute(f"drop table if exists {CARGA}")
        criar_tabela(cursor, CARGA)
        origem = Path(args.arquivo).name
        t = time.perf_counter()
        resultado = cursor.bulkcopy(
            CARGA,
            (tuple(linha) + (origem,) for linha in leitor),
            batch_size=20_000,
            timeout=1800,
            table_lock=True,
            column_mappings=COLUNAS + ["arquivo_origem"],
        )
        publicar(cursor, existe, args.substituir)
        segundos = time.perf_counter() - t
    conexao.close()
    print(f"Linhas: {resultado['rows_copied']:,}")
    print(f"Tempo de carga: {segundos:.1f} s")


if __name__ == "__main__":
    main()
