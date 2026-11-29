{{ config(
    tags=['staging', 'momo_core']
) }}

{%- set yaml_metadata -%}
source_model:
    momo_core: agent
ldts: "load_ts"
rsrc: "record_source"
hashed_columns:
    hk_agent_h:
        - agent_code
    hd_agent_s:
        is_hashdiff: true
        columns:
            - agent_name
            - region
            - tier
{%- endset -%}

{{ datavault4dbt.stage(yaml_metadata=yaml_metadata) }}
