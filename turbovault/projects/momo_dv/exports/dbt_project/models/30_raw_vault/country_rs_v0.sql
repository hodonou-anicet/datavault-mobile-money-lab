{{ config(
    tags=['satellite', 'reference', 'raw_vault']
) }}

{%- set yaml_metadata -%}
source_model: stg__momo_core__country
parent_ref_keys:
    - country_code
src_hashdiff: hd_country_rs
src_payload:
    - country_name
    - currency
    - utc_offset_hours
{%- endset -%}

{{ datavault4dbt.ref_sat_v0(yaml_metadata=yaml_metadata) }}
