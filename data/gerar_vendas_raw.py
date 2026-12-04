#!/usr/bin/env python3

import csv
import os
import time
import uuid
from datetime import date

import numpy as np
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
OUTPUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendas_raw.tsv")

UFS = {
    "SP": (46.0, ["São Paulo", "Campinas", "Santos", "Ribeirão Preto", "Sorocaba"]),
    "MG": (21.4, ["Belo Horizonte", "Uberlândia", "Contagem", "Juiz de Fora"]),
    "RJ": (17.2, ["Rio de Janeiro", "Niterói", "Duque de Caxias", "Petrópolis"]),
    "BA": (14.1, ["Salvador", "Feira de Santana", "Vitória da Conquista"]),
    "PR": (11.4, ["Curitiba", "Londrina", "Maringá", "Ponta Grossa"]),
    "RS": (10.9, ["Porto Alegre", "Caxias do Sul", "Pelotas", "Santa Maria"]),
    "PE": (9.6, ["Recife", "Olinda", "Caruaru", "Jaboatão dos Guararapes"]),
    "CE": (9.2, ["Fortaleza", "Juazeiro do Norte", "Sobral"]),
    "PA": (8.1, ["Belém", "Ananindeua", "Santarém"]),
    "SC": (7.6, ["Florianópolis", "Joinville", "Blumenau", "Chapecó"]),
    "GO": (7.1, ["Goiânia", "Anápolis", "Aparecida de Goiânia"]),
    "MA": (7.0, ["São Luís", "Imperatriz", "Caxias"]),
    "PB": (4.0, ["João Pessoa", "Campina Grande"]),
    "ES": (4.0, ["Vitória", "Vila Velha", "Serra"]),
    "AM": (4.0, ["Manaus", "Parintins"]),
    "MT": (3.6, ["Cuiabá", "Rondonópolis", "Várzea Grande"]),
    "RN": (3.3, ["Natal", "Mossoró"]),
    "AL": (3.1, ["Maceió", "Arapiraca"]),
    "PI": (3.3, ["Teresina", "Parnaíba"]),
    "MS": (2.8, ["Campo Grande", "Dourados"]),
    "DF": (2.8, ["Brasília", "Taguatinga"]),
    "SE": (2.2, ["Aracaju", "Nossa Senhora do Socorro"]),
    "RO": (1.6, ["Porto Velho", "Ji-Paraná"]),
    "TO": (1.6, ["Palmas", "Araguaína"]),
    "AC": (0.8, ["Rio Branco", "Cruzeiro do Sul"]),
    "AP": (0.8, ["Macapá", "Santana"]),
    "RR": (0.6, ["Boa Vista", "Rorainópolis"]),
}

CATEGORIAS = {
    "Móveis, Casa & Decoração": (
        [
            "Sofá Retrátil 3 Lugares",
            "Mesa de Jantar 1,80m",
            "Estante Industrial",
            "Cadeira Estofada",
            "Luminária de Piso",
        ],
        80,
        3500,
    ),
    "Eletrônicos, Áudio & Vídeo": (
        [
            'Monitor 27" Gamer',
            'Smart TV 55" 4K',
            "Fone Bluetooth",
            "Caixa de Som Portátil",
            'Tablet 10"',
        ],
        120,
        6000,
    ),
    "Informática & Acessórios": (
        ["Teclado Mecânico", "Mouse Sem Fio", 'Notebook 15,6" i5', "SSD 1TB", "Webcam Full HD"],
        40,
        7000,
    ),
    "Moda, Calçados & Acessórios": (
        ["Tênis Esportivo", "Camiseta Básica", "Jaqueta Jeans", "Bolsa de Couro", "Relógio Casual"],
        30,
        900,
    ),
    "Beleza & Saúde": (
        [
            "Perfume 100ml",
            "Kit Skincare",
            "Secador de Cabelo",
            "Barbeador Elétrico",
            "Protetor Solar FPS 50",
        ],
        15,
        600,
    ),
    "Esporte, Lazer & Aventura": (
        [
            "Bicicleta Aro 29",
            "Bola de Futebol",
            "Barraca 4 Pessoas",
            "Halteres 10kg",
            "Esteira Elétrica",
        ],
        25,
        4000,
    ),
    "Livros, Papelaria & Games": (
        [
            'Livro "Dom Casmurro"',
            "Console de Videogame",
            "Caderno Universitário",
            "Jogo de Tabuleiro",
            "Kit Canetas",
        ],
        10,
        3500,
    ),
    "Eletrodomésticos": (
        [
            "Geladeira Frost Free",
            "Fogão 5 Bocas",
            "Air Fryer 5L",
            "Aspirador Robô",
            "Micro-ondas 30L",
        ],
        150,
        5500,
    ),
}
MARCAS = [
    "Aurora",
    "Brasil Tech",
    "Nova",
    "Prime",
    "Ibirapuera",
    "Tupi",
    "Solaris",
    "Vértice",
    "Cerrado",
    "Atlântica",
]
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


def main():
    t0 = time.perf_counter()
    Faker.seed(SEED)
    fake = Faker("pt_BR")
    rng = np.random.default_rng(SEED)
    np.random.seed(SEED)

    n_dup = int(N_TOTAL * DUP_PCT)
    n = N_TOTAL - n_dup

    clientes, produtos = build_pools(fake, rng)

    ufs = list(UFS)
    p_uf = np.array([UFS[u][0] for u in ufs])
    p_uf /= p_uf.sum()
    cli_uf = rng.choice(len(ufs), size=N_CLIENTES, p=p_uf)
    cli_cidade = [UFS[ufs[i]][1][rng.integers(len(UFS[ufs[i]][1]))] for i in cli_uf]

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

    with open(OUTPUT, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", quoting=csv.QUOTE_MINIMAL, lineterminator="\n")
        w.writerow(COLUNAS)
        w.writerows(rows_final)

    elapsed = time.perf_counter() - t0
    size_mb = os.path.getsize(OUTPUT) / (1024 * 1024)
    print(f"Arquivo: {OUTPUT}")
    print(f"Linhas: {len(rows_final):,} (unicas: {n:,} | duplicadas: {n_dup:,})")
    print(f"Tamanho: {size_mb:.2f} MB")
    print(f"Tempo total: {elapsed:.2f} s")


if __name__ == "__main__":
    main()
