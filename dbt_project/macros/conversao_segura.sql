{% macro conversao_segura(expressao, tipo) %}
    {{- adapter.dispatch('conversao_segura', 'vendas')(expressao, tipo) -}}
{% endmacro %}

{% macro default__conversao_segura(expressao, tipo) %}
    {{- 'try_cast(' ~ expressao ~ ' as ' ~ tipo ~ ')' -}}
{% endmacro %}

{% macro bigquery__conversao_segura(expressao, tipo) %}
    {{- 'safe_cast(' ~ expressao ~ ' as ' ~ tipo ~ ')' -}}
{% endmacro %}
