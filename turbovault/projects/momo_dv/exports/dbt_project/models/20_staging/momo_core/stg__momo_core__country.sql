{{ config(
    tags=['staging', 'momo_core']
) }}

{%- set yaml_metadata -%}
source_model:
    momo_core: country
ldts: "load_ts"
rsrc: "record_source"
hashed_columns:
    hd_country_rs:
        is_hashdiff: true
        columns:
            - country_name
            - currency
            - utc_offset_hours
{%- endset -%}

{{ datavault4dbt.stage(yaml_metadata=yaml_metadata) }}
