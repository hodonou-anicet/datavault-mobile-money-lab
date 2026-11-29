{{ config(
    tags=['satellite', 'raw_vault', 'customer']
) }}

{%- set yaml_metadata -%}
source_model: stg__momo_core__customer
parent_hashkey: hk_customer_h
src_hashdiff: hd_customer_profile_s
src_payload:
    - kyc_level
    - segment
    - city
    - updated_at
{%- endset -%}

{{ datavault4dbt.sat_v0(yaml_metadata=yaml_metadata) }}
