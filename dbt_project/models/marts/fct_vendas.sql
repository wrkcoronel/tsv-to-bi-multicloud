with numerado as (

    select
        *,
        row_number() over (partition by id_venda order by enviado_em desc) as ordem
    from {{ ref('stg_vendas') }}

)

select
    id_venda,
    data_pedido,
    cliente_nome,
    cliente_email,
    cidade,
    uf,
    categoria,
    produto_nome,
    quantidade,
    valor_unitario,
    cast(quantidade * valor_unitario as {{ tipo_decimal() }}) as valor_total,
    status_pedido,
    enviado_em
from numerado
where ordem = 1
