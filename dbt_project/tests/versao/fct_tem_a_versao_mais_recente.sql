with ultima as (

    select
        id_venda,
        max(carregado_em) as carregado_em
    from {{ ref('stg_vendas') }}
    where motivo_rejeicao is null
    group by id_venda

)

select
    ultima.id_venda,
    ultima.carregado_em as esperado,
    fct.carregado_em as obtido
from ultima
left join {{ ref('fct_vendas') }} as fct on ultima.id_venda = fct.id_venda
where fct.carregado_em is null or fct.carregado_em <> ultima.carregado_em
