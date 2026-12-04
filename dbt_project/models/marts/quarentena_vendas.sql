select
    id_venda,
    motivo_rejeicao,
    valor_rejeitado,
    arquivo_origem,
    carregado_em
from {{ ref('stg_vendas') }}
where motivo_rejeicao is not null
