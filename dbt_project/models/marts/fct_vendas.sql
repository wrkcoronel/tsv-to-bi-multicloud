with

{% if is_incremental() %}
    atual as (

        select
            coalesce(
                max(carregado_em),
                cast('1900-01-01' as {{ dbt.type_timestamp() }})
            ) as ultima_carga
        from {{ this }}

    ),
{% endif %}

validas as (

    select stg.*
    from {{ ref('stg_vendas') }} as stg
    {% if is_incremental() %}
        cross join atual
    {% endif %}
    where
        stg.motivo_rejeicao is null
        {% if is_incremental() %}
            and stg.carregado_em > atual.ultima_carga
        {% endif %}

),

numerado as (

    select
        *,
        row_number() over (
            partition by id_venda
            order by carregado_em desc, arquivo_origem desc, enviado_em desc
        ) as ordem
    from validas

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
    enviado_em,
    arquivo_origem,
    carregado_em
from numerado
where ordem = 1
