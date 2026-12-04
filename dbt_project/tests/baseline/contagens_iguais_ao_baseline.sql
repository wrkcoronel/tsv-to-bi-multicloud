with obtido as (

    select
        'linhas_lidas' as metrica,
        count(*) as valor
    from {{ source('raw', 'vendas_raw') }}

    union all

    select
        'linhas_finais' as metrica,
        count(*) as valor
    from {{ ref('fct_vendas') }}

    union all

    select
        'valor_unitario_nulo' as metrica,
        count(*) as valor
    from {{ ref('fct_vendas') }}
    where valor_unitario is null

    union all

    select
        'linhas_com_espaco' as metrica,
        count(distinct id_venda) as valor
    from {{ source('raw', 'vendas_raw') }}
    where
        cliente_nome <> trim(cliente_nome)
        or cliente_email <> trim(cliente_email)
        or cidade <> trim(cidade)
        or uf <> trim(uf)
        or categoria <> trim(categoria)
        or produto_nome <> trim(produto_nome)
        or status_pedido <> trim(status_pedido)

),

esperado as (

    select
        'linhas_lidas' as metrica,
        200000 as valor
    union all
    select
        'linhas_finais' as metrica,
        198000 as valor
    union all
    select
        'valor_unitario_nulo' as metrica,
        3960 as valor
    union all
    select
        'linhas_com_espaco' as metrica,
        1980 as valor

)

select
    esperado.metrica,
    esperado.valor as esperado,
    obtido.valor as obtido
from esperado
left join obtido on esperado.metrica = obtido.metrica
where obtido.valor is null or obtido.valor <> esperado.valor
