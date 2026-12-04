with obtido as (

    select
        status_pedido as metrica,
        sum(valor_total) as valor
    from {{ ref('fct_vendas') }}
    group by status_pedido

    union all

    select
        'Concluído SP' as metrica,
        sum(valor_total) as valor
    from {{ ref('fct_vendas') }}
    where status_pedido = 'Concluído' and uf = 'SP'

),

esperado as (

    select
        'Concluído' as metrica,
        404080771.16 as valor
    union all
    select
        'Pendente' as metrica,
        68138591.44 as valor
    union all
    select
        'Devolvido' as metrica,
        44547357.35 as valor
    union all
    select
        'Cancelado' as metrica,
        44539446.19 as valor
    union all
    select
        'Concluído SP' as metrica,
        90805405.69 as valor

)

select
    esperado.metrica,
    esperado.valor as esperado,
    obtido.valor as obtido
from esperado
left join obtido on esperado.metrica = obtido.metrica
where obtido.valor is null or obtido.valor <> esperado.valor
