{{ config(
    tags=['satellite', 'record_tracking', 'raw_vault', 'wallet']
) }}

{%- set yaml_metadata -%}
source_models:
    - name: stg__momo_core__wallet
      rsrc_static: "MOMO_CORE/%/WALLET"
tracked_hashkey: hk_wallet_h
{%- endset -%}

{{ datavault4dbt.rec_track_sat(yaml_metadata=yaml_metadata) }}
