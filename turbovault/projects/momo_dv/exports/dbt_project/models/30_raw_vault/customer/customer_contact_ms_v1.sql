{{ config(
    materialized='view',
    tags=['satellite', 'v1', 'raw_vault', 'customer']
) }}

{%- set yaml_metadata -%}
sat_v0: customer_contact_ms_v0
hashkey: hk_customer_h
hashdiff: hd_customer_contact_ms
ma_attribute:
    - contact_type
add_is_current_flag: true
{%- endset -%}

{{ datavault4dbt.ma_sat_v1(yaml_metadata=yaml_metadata) }}
