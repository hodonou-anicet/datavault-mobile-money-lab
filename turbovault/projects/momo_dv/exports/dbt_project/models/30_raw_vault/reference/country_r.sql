{{ config(
    materialized='view',
    tags=['reference_table', 'raw_vault']
) }}

{%- set yaml_metadata -%}
ref_hub: country_rh
ref_satellites:
    country_rs_v1:
historized: 'latest'
{%- endset -%}

{{ datavault4dbt.ref_table(yaml_metadata=yaml_metadata) }}
