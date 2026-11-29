{{ config(
    materialized='view',
    tags=['satellite', 'v1', 'raw_vault', 'agent']
) }}

{%- set yaml_metadata -%}
sat_v0: agent_s_v0
hashkey: hk_agent_h
hashdiff: hd_agent_s
add_is_current_flag: true
{%- endset -%}

{{ datavault4dbt.sat_v1(yaml_metadata=yaml_metadata) }}
