{# The few things DuckDB and Snowflake spell differently. #}

{% macro generate_schema_name(custom_schema_name, node) -%}
  {{ custom_schema_name | trim if custom_schema_name else target.schema }}
{%- endmacro %}

{% macro utc_to_local(ts, tz) -%}{{ adapter.dispatch('utc_to_local')(ts, tz) }}{%- endmacro %}
{% macro duckdb__utc_to_local(ts, tz) -%}timezone({{ tz }}, timezone('UTC', {{ ts }})){%- endmacro %}
{% macro snowflake__utc_to_local(ts, tz) -%}convert_timezone('UTC', {{ tz }}, {{ ts }}){%- endmacro %}

{# 0 is Sunday midnight to 1 a.m., 167 is Saturday 11 p.m. to midnight. #}
{% macro hour_of_week(ts) -%}(extract(dayofweek from {{ ts }}) * 24 + extract(hour from {{ ts }})){%- endmacro %}

{# The hour-ending stamp that an instant falls in: 06:53 and 07:00 both give 07:00. #}
{% macro hour_ending(ts) -%}
  case when {{ ts }} = date_trunc('hour', {{ ts }}) then {{ ts }}
       else date_trunc('hour', {{ ts }}) + interval '1 hour' end
{%- endmacro %}
