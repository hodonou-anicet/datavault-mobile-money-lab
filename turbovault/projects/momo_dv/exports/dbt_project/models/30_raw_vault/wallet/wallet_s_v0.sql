{{ config(
    tags=['satellite', 'raw_vault', 'wallet']
) }}

{%- set yaml_metadata -%}
source_model: stg__momo_core__wallet
parent_hashkey: hk_wallet_h
src_hashdiff: hd_wallet_s
src_payload:
    - wallet_type
    - currency
    - status
    - opened_at
{%- endset -%}

{{ datavault4dbt.sat_v0(yaml_metadata=yaml_metadata) }}
