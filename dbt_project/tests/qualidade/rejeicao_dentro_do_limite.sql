select
    carregado_em,
    arquivo_origem,
    sum(case when motivo_rejeicao is not null then 1 else 0 end) as rejeitadas,
    count(*) as total
from {{ ref('stg_vendas') }}
group by carregado_em, arquivo_origem
having
    sum(case when motivo_rejeicao is not null then 1 else 0 end) * 1000
    > count(*) * {{ var('limite_rejeicao_por_mil', 5) }}
