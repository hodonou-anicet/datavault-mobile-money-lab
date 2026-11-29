{{ config(
    tags=['staging', 'momo_core']
) }}

{%- set yaml_metadata -%}
source_model:
    momo_core: wallet
ldts: "load_ts"
rsrc: "record_source"
hashed_columns:
    hk_wallet_h:
        - wallet_id
    hk_customer_h:
        - country_code
        - customer_id
    hk_customer_wallet_l:
        - country_code
        - customer_id
        - wallet_id
    hd_wallet_s:
        is_hashdiff: true
        columns:
            - wallet_type
            - currency
            - status
            - opened_at
{%- endset -%}

{{ datavault4dbt.stage(yaml_metadata=yaml_metadata) }}
