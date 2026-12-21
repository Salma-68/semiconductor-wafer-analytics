{#- Creates an index on a model after it is built (used by the intermediate tables). -#}
{% macro create_index(relation, column, prefix=40) -%}
    create index idx_{{ relation.identifier }}_{{ column }} on {{ relation }} ({{ column }}({{ prefix }}))
{%- endmacro %}
