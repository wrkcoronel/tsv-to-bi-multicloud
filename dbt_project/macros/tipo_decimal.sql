{% macro tipo_decimal() %}{{ adapter.dispatch('tipo_decimal', 'vendas')() }}{% endmacro %}

{% macro default__tipo_decimal() %}decimal(18, 2){% endmacro %}

{% macro bigquery__tipo_decimal() %}numeric{% endmacro %}
