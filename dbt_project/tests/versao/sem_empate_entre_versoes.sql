select
    id_venda,
    carregado_em,
    arquivo_origem
from {{ ref('stg_vendas') }}
where motivo_rejeicao is null
group by id_venda, carregado_em, arquivo_origem
having
    count(distinct status_pedido) > 1
    or count(distinct quantidade) > 1
    or count(distinct valor_unitario) > 1
    or count(distinct enviado_em) > 1
