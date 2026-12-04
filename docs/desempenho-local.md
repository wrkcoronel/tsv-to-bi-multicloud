# Teste de desempenho local

Medição de 03/12/2026 com o arquivo padrão da época (200.000 linhas, cerca de 37 MB, ainda
sem a coluna `enviado_em`).

## Máquina

| Item | Valor |
|---|---|
| CPU | AMD Ryzen 7 5700X, 8 núcleos e 16 threads |
| RAM | 16 GB (2 x 8 GB a 2666 MT/s) |
| Disco | ADATA SU650, SSD SATA de 224 GB |
| Sistema | Windows 10 IoT Enterprise LTSC (10.0.19044) |
| Software | Python 3.13.17, dbt Core 1.12.8, dbt-duckdb 1.11.1, DuckDB 2.0.1 |

## Método

- **Baseline por etapa:** uma execução de aquecimento e 5 medidas no mesmo processo, com
  `time.perf_counter`.
- **Processo completo:** 5 execuções de cada pipeline, do início ao fim do comando.
- **dbt:** `dbt build` com 4 threads, sobre um banco já existente. Os tempos internos vêm de
  `target/run_results.json`.
- **Memória:** `tracemalloc`, em execução separada. Conta só alocações do Python.
- **`strptime`:** teste isolado com 198.000 conversões de uma mesma data, menor de 3 repetições.

Os valores são medianas, salvo indicação, com arquivos provavelmente já em cache. Os scripts de
medição não fazem parte do repositório.

## Baseline: 2,7 s

| Etapa | Tempo |
|---|---|
| Ler, deduplicar e transformar | 2,37 s |
| Somente ler o CSV (parte da etapa acima) | 0,38 s |
| Resumo das receitas | 0,11 s |
| Gravar o resultado (apenas com `--output`) | 0,84 s |

Pico de memória: 246 MB, porque todos os registros ficam em memória.

O maior custo isolado é a conversão da data: `datetime.strptime` levou 1,00 s no teste isolado,
contra 0,025 s de `datetime.fromisoformat`. O baseline continua usando `strptime`.

## dbt: 4,55 s

| Parte | Tempo |
|---|---|
| Execução de models e testes | 0,95 s |
| Restante: inicialização, leitura do projeto e encerramento | cerca de 3,6 s |

| Item mais lento | Tempo |
|---|---|
| `fct_vendas` | 0,45 s |
| `contagens_iguais_ao_baseline` (lê o TSV de novo) | 0,22 s |
| `stg_vendas` | 0,11 s |

Os itens rodam em paralelo, então seus tempos se sobrepõem. Os totais dos dois pipelines não são
diretamente comparáveis: o dbt também grava um banco e, na época, rodava 8 testes.
