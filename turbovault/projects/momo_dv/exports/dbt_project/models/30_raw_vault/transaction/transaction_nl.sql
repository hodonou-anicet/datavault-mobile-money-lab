{{ config(
    tags=['link', 'non_historized', 'raw_vault', 'transaction']
) }}

{%- set yaml_metadata -%}
source_models:
    - name: stg__momo_core__transaction
      rsrc_static: "MOMO_CORE/%/TRANSACTION"
link_hashkey: hk_transaction_nl
foreign_hashkeys:
    - hk_sender_wallet_h
    - hk_receiver_wallet_h
    - hk_agent_h
payload:
    - txn_id
    - txn_ts_local
    - txn_type
    - amount
    - fee
    - currency
    - status
    - country_code
{%- endset -%}

{{ datavault4dbt.nh_link(yaml_metadata=yaml_metadata) }}
