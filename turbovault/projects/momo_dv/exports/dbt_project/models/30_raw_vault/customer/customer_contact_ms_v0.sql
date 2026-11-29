{{ config(
    tags=['satellite', 'multi_active', 'raw_vault', 'customer']
) }}

{%- set yaml_metadata -%}
source_model: stg__momo_core__customer_contact
parent_hashkey: hk_customer_h
src_hashdiff: hd_customer_contact_ms
src_ma_key:
    - contact_type
src_payload:
    - contact_value
{%- endset -%}

{{ datavault4dbt.ma_sat_v0(yaml_metadata=yaml_metadata) }}
