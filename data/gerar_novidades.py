#!/usr/bin/env python3

import csv
import random
import uuid
from pathlib import Path

PASTA = Path(__file__).resolve().parent
ENTRADA = PASTA / "vendas_raw.tsv"
SAIDA = PASTA / "vendas_novidades.tsv"
SEED = 7
N_ALTERADAS = 1_000
N_NOVAS = 2_000
ENVIADO_EM = "2025-12-02 00:00:00"
DATA_NOVAS = "2025-12-01 12:00:00"
INVALIDAS = [("valor_unitario", "abc")] * 3 + [("quantidade", "dois")] * 2


def ler_vendas():
    with open(ENTRADA, encoding="utf-8", newline="") as f:
        leitor = csv.DictReader(f, delimiter="\t")
        vendas = {}
        for linha in leitor:
            limpa = {coluna: valor.strip() for coluna, valor in linha.items()}
            vendas.setdefault(limpa["id_venda"], limpa)
        return leitor.fieldnames, list(vendas.values())


def main():
    rng = random.Random(SEED)
    colunas, vendas = ler_vendas()
    com_valor = [v for v in vendas if v["valor_unitario"] not in ("", "NULL")]
    pendentes = [v for v in com_valor if v["status_pedido"] == "Pendente"]

    alteradas = [
        {**v, "status_pedido": "Concluído", "enviado_em": ENVIADO_EM}
        for v in rng.sample(pendentes, N_ALTERADAS)
    ]
    novas = [
        {
            **v,
            "id_venda": str(uuid.UUID(int=rng.getrandbits(128), version=4)),
            "data_pedido": DATA_NOVAS,
            "enviado_em": ENVIADO_EM,
        }
        for v in rng.sample(com_valor, N_NOVAS)
    ]
    invalidas = [
        {
            **v,
            "id_venda": str(uuid.UUID(int=rng.getrandbits(128), version=4)),
            "enviado_em": ENVIADO_EM,
            coluna: valor,
        }
        for v, (coluna, valor) in zip(rng.sample(com_valor, len(INVALIDAS)), INVALIDAS)
    ]

    with open(SAIDA, "w", encoding="utf-8", newline="") as f:
        escritor = csv.DictWriter(f, fieldnames=colunas, delimiter="\t", lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(alteradas + novas + invalidas)

    print(f"Arquivo: {SAIDA}")
    print(f"Alteradas: {len(alteradas):,} | novas: {len(novas):,} | invalidas: {len(invalidas)}")


if __name__ == "__main__":
    main()
