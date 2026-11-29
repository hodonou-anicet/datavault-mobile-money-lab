{{ config(
    materialized='view',
    tags=['satellite', 'v1', 'raw_vault', 'wallet']
) }}

{%- set yaml_metadata -%}
sat_v0: wallet_s_v0
hashkey: hk_wallet_h
hashdiff: hd_wallet_s
add_is_current_flag: true
{%- endset -%}

{{ datavault4dbt.sat_v1(yaml_metadata=yaml_metadata) }}
