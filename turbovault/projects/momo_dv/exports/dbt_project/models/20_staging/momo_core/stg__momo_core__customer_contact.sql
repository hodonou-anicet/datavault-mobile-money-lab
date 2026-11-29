{{ config(
    tags=['staging', 'momo_core']
) }}

{%- set yaml_metadata -%}
source_model:
    momo_core: customer_contact
ldts: "load_ts"
rsrc: "record_source"
hashed_columns:
    hk_customer_h:
        - country_code
        - customer_id
    hd_customer_contact_ms:
        is_hashdiff: true
        columns:
            - contact_value
            - contact_type
multi_active_config:
    multi_active_key: 'contact_type'
    main_hashkey_column: 'hk_customer_h'
{%- endset -%}

{{ datavault4dbt.stage(yaml_metadata=yaml_metadata) }}
