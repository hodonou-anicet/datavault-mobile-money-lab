{{ config(
    tags=['staging', 'momo_core']
) }}

{%- set yaml_metadata -%}
source_model:
    momo_core: customer
ldts: "load_ts"
rsrc: "record_source"
hashed_columns:
    hk_customer_h:
        - country_code
        - customer_id
    hd_customer_identity_s:
        is_hashdiff: true
        columns:
            - first_name
            - last_name
            - birth_date
            - gender
    hd_customer_profile_s:
        is_hashdiff: true
        columns:
            - kyc_level
            - segment
            - city
            - updated_at
{%- endset -%}

{{ datavault4dbt.stage(yaml_metadata=yaml_metadata) }}
