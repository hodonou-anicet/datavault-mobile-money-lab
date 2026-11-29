{{ config(
    tags=['hub', 'raw_vault', 'wallet']
) }}

{%- set yaml_metadata -%}
source_models:
    - name: stg__momo_core__wallet
      rsrc_static: "MOMO_CORE/%/WALLET"
      bk_columns:
          - wallet_id
hashkey: hk_wallet_h
business_keys:
    - wallet_id
{%- endset -%}

{{ datavault4dbt.hub(yaml_metadata=yaml_metadata) }}
