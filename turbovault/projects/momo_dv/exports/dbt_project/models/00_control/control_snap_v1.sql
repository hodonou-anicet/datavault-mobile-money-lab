{{ config(
    materialized='view',
    tags=['snapshot_control', 'control']
) }}

{%- set yaml_metadata -%}
control_snap_v0: control_snap_v0
log_logic:
    monthly:
        duration: 5
        unit: 'YEAR'
    weekly:
        duration: 1
        unit: 'YEAR'
    yearly:
        forever: true
    daily:
        duration: 3
        unit: 'MONTH'
{%- endset -%}

{{ datavault4dbt.control_snap_v1(yaml_metadata=yaml_metadata) }}
