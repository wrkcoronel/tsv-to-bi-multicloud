{% macro colunas_ingestao() %}
    {{- adapter.dispatch('colunas_ingestao', 'vendas')() -}}
{% endmacro %}

{% macro default__colunas_ingestao() %}
    {{- 'arquivo_origem, carregado_em' -}}
{% endmacro %}

{% macro athena__colunas_ingestao() %}
    {{- '"$path" as arquivo_origem, '
        ~ 'cast("$file_modified_time" as timestamp(3)) as carregado_em' -}}
{% endmacro %}

{% macro bigquery__colunas_ingestao() %}
    {{- 'cast(null as string) as arquivo_origem, carregado_em' -}}
{% endmacro %}
