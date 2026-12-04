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
        nullif(nullif(trim(enviado_em), ''), 'NULL') as enviado_em,
        {{ colunas_ingestao() }}
    from {{ source('raw', 'vendas_raw') }}

),

tipado as (

    select
        limpo.*,
        {{ conversao_segura('data_pedido', dbt.type_timestamp()) }} as data_pedido_tipada,
        {{ conversao_segura('quantidade', dbt.type_int()) }} as quantidade_tipada,
        {{ conversao_segura('valor_unitario', tipo_decimal()) }} as valor_unitario_tipado,
        {{ conversao_segura('enviado_em', dbt.type_timestamp()) }} as enviado_em_tipado
    from limpo

)

select
    id_venda,
    data_pedido_tipada as data_pedido,
    cliente_nome,
    cliente_email,
    cidade,
    uf,
    categoria,
    produto_nome,
    quantidade_tipada as quantidade,
    valor_unitario_tipado as valor_unitario,
    status_pedido,
    enviado_em_tipado as enviado_em,
    arquivo_origem,
    carregado_em,
    case
        when id_venda is null then 'id_venda vazio'
        when data_pedido_tipada is null then 'data_pedido invalida'
        when quantidade_tipada is null then 'quantidade invalida'
        when valor_unitario is not null and valor_unitario_tipado is null
            then 'valor_unitario invalido'
        when enviado_em_tipado is null then 'enviado_em invalido'
    end as motivo_rejeicao,
    case
        when id_venda is null then data_pedido
        when data_pedido_tipada is null then data_pedido
        when quantidade_tipada is null then quantidade
        when valor_unitario is not null and valor_unitario_tipado is null then valor_unitario
        when enviado_em_tipado is null then enviado_em
    end as valor_rejeitado
from tipado
