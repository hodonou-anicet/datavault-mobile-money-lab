{{ config(
    tags=['satellite', 'raw_vault', 'customer']
) }}

{%- set yaml_metadata -%}
source_model: stg__momo_core__customer
parent_hashkey: hk_customer_h
src_hashdiff: hd_customer_identity_s
src_payload:
    - first_name
    - last_name
    - birth_date
    - gender
{%- endset -%}

{{ datavault4dbt.sat_v0(yaml_metadata=yaml_metadata) }}
