with limpo as (

    select
        nullif(nullif(trim(id_venda), ''), 'NULL') as id_venda,
        nullif(nullif(trim(data_pedido), ''), 'NULL') as data_pedido,
        nullif(nullif(trim(cliente_nome), ''), 'NULL') as cliente_nome,
        nullif(nullif(trim(cliente_email), ''), 'NULL') as cliente_email,
        nullif(nullif(trim(cidade), ''), 'NULL') as cidade,
        nullif(nullif(trim(uf), ''), 'NULL') as uf,
        nullif(nullif(trim(categoria), ''), 'NULL') as categoria,
        nullif(nullif(trim(produto_nome), ''), 'NULL') as produto_nome,
        nullif(nullif(trim(quantidade), ''), 'NULL') as quantidade,
        nullif(nullif(trim(valor_unitario), ''), 'NULL') as valor_unitario,
        nullif(nullif(trim(status_pedido), ''), 'NULL') as status_pedido,
        nullif(nullif(trim(enviado_em), ''), 'NULL') as enviado_em
    from {{ source('raw', 'vendas_raw') }}

)

select
    id_venda,
    cast(data_pedido as {{ dbt.type_timestamp() }}) as data_pedido,
    cliente_nome,
    cliente_email,
    cidade,
    uf,
    categoria,
    produto_nome,
    cast(quantidade as {{ dbt.type_int() }}) as quantidade,
    cast(valor_unitario as {{ tipo_decimal() }}) as valor_unitario,
    status_pedido,
    cast(enviado_em as {{ dbt.type_timestamp() }}) as enviado_em
from limpo
