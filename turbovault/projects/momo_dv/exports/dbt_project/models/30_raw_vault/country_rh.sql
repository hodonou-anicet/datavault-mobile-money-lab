{{ config(
    tags=['hub', 'reference', 'raw_vault']
) }}

{%- set yaml_metadata -%}
source_models:
    - name: stg__momo_core__country
      rsrc_static: "REFDATA/COUNTRY"
      ref_keys:
        - country_code
ref_keys:
    - country_code
{%- endset -%}

{{ datavault4dbt.ref_hub(yaml_metadata=yaml_metadata) }}
