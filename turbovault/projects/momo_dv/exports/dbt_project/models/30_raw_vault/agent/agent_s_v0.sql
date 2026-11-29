{{ config(
    tags=['satellite', 'raw_vault', 'agent']
) }}

{%- set yaml_metadata -%}
source_model: stg__momo_core__agent
parent_hashkey: hk_agent_h
src_hashdiff: hd_agent_s
src_payload:
    - agent_name
    - region
    - tier
{%- endset -%}

{{ datavault4dbt.sat_v0(yaml_metadata=yaml_metadata) }}
