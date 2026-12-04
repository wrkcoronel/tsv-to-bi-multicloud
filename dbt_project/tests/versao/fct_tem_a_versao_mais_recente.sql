with ultima as (

    select
        id_venda,
        max(enviado_em) as enviado_em
    from {{ ref('stg_vendas') }}
    group by id_venda

)

select
    ultima.id_venda,
    ultima.enviado_em as esperado,
    fct.enviado_em as obtido
from ultima
left join {{ ref('fct_vendas') }} as fct on ultima.id_venda = fct.id_venda
where fct.enviado_em is null or fct.enviado_em <> ultima.enviado_em
