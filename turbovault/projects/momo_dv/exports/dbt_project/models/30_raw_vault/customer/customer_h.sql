{{ config(
    tags=['hub', 'raw_vault', 'customer']
) }}

{%- set yaml_metadata -%}
source_models:
    - name: stg__momo_core__customer
      rsrc_static: "MOMO_CORE/%/CUSTOMER"
      bk_columns:
          - country_code
          - customer_id
    - name: stg__momo_core__customer_contact
      rsrc_static: "MOMO_CORE/%/CONTACT"
      bk_columns:
          - country_code
          - customer_id
hashkey: hk_customer_h
business_keys:
    - country_code
    - customer_id
{%- endset -%}

{{ datavault4dbt.hub(yaml_metadata=yaml_metadata) }}
