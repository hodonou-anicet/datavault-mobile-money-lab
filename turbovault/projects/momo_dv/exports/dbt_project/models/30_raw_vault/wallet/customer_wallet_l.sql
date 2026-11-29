{{ config(
    tags=['link', 'raw_vault', 'wallet']
) }}

{%- set yaml_metadata -%}
source_models:
    - name: stg__momo_core__wallet
      rsrc_static: "MOMO_CORE/%/WALLET"
link_hashkey: hk_customer_wallet_l
foreign_hashkeys:
    - hk_customer_h
    - hk_wallet_h
{%- endset -%}

{{ datavault4dbt.link(yaml_metadata=yaml_metadata) }}
