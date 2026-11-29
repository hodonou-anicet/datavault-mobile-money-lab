{{ config(
    tags=['staging', 'momo_core']
) }}

{%- set yaml_metadata -%}
source_model:
    momo_core: transaction
ldts: "load_ts"
rsrc: "record_source"
hashed_columns:
    hk_sender_wallet_h:
        - sender_wallet_id
    hk_receiver_wallet_h:
        - receiver_wallet_id
    hk_agent_h:
        - agent_code
    hk_transaction_nl:
        - sender_wallet_id
        - receiver_wallet_id
        - agent_code
        - txn_id
{%- endset -%}

{{ datavault4dbt.stage(yaml_metadata=yaml_metadata) }}
