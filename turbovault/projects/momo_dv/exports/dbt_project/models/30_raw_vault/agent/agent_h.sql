{{ config(
    tags=['hub', 'raw_vault', 'agent']
) }}

{%- set yaml_metadata -%}
source_models:
    - name: stg__momo_core__agent
      rsrc_static: "MOMO_CORE/%/AGENT"
      bk_columns:
          - agent_code
hashkey: hk_agent_h
business_keys:
    - agent_code
{%- endset -%}

{{ datavault4dbt.hub(yaml_metadata=yaml_metadata) }}
