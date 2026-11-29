{{ config(
    tags=['satellite', 'non_historized', 'raw_vault', 'transaction']
) }}

{%- set yaml_metadata -%}
source_model: stg__momo_core__transaction
parent_hashkey: hk_transaction_nl
src_payload:
    - txn_type
    - amount
    - fee
    - currency
    - status
{%- endset -%}

{{ datavault4dbt.nh_sat(yaml_metadata=yaml_metadata) }}
