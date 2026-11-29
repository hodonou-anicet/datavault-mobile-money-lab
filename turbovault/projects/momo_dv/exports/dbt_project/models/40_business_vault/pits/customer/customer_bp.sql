{{ config(
    materialized='incremental',
    tags=['pit', 'business_vault'],
    post_hook="{{ datavault4dbt.clean_up_pit('control_snap_v1') }}"
) }}

{%- set yaml_metadata -%}
tracked_entity: customer_h
hashkey: hk_customer_h
sat_names:
    - customer_identity_s_v0
    - customer_profile_s_v0
snapshot_relation: control_snap_v1
snapshot_trigger_column: is_active
dimension_key: hk_customer_d
{%- endset -%}

{{ datavault4dbt.pit(yaml_metadata=yaml_metadata) }}
