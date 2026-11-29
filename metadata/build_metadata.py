#!/usr/bin/env python3
"""
Build the TurboVault Engine metadata workbook (metadata/mobile_money_dv.xlsx)
for the synthetic mobile money Data Vault.

The workbook is generated from this script so that every modelling decision is
reviewable as a plain-text diff in Git. Re-run after any change:

    python metadata/build_metadata.py

Sheet / column layout follows TurboVault Engine's Excel metadata format
(docs/04_concepts/02_excel-metadata-format.md and TurboVault_TPCH_Data.xlsx).

Model overview
--------------
Hubs        customer_h (composite BK: country_code + customer_id, 2 sources)
            wallet_h, agent_h
Links       customer_wallet_l (composite hub key inside a link)
NH link     transaction_nl  (wallet_h referenced twice: sender & receiver,
                             optional receiver / agent, txn_id as dependent key)
Satellites  customer_identity_s, customer_profile_s, wallet_s, agent_s
MA sat      customer_contact_ms (multi-active key: contact_type)
NH sat      transaction_nhs
Reference   country_rh + country_rs -> country_r
PIT         customer_bp (customer_identity_s + customer_profile_s)
"""
from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

OUT = Path(__file__).with_name("mobile_money_dv.xlsx")

SRC = "MOMO_CORE"
SCHEMA = "raw_momo"
GROUP_CUSTOMER, GROUP_WALLET, GROUP_AGENT, GROUP_TXN, GROUP_REF = (
    "customer", "wallet", "agent", "transaction", "reference")

sheets: dict[str, tuple[list[str], list[list]]] = {}

# --------------------------------------------------------------------------- sources
sheets["source_data"] = (
    ["Source_table_identifier", "Source_System", "Source_Schema_Physical_Name",
     "Source_Table_Physical_Name", "Record_Source_Column",
     "Static_Part_of_Record_Source_Column", "Load_Date_Column"],
    [
        ["SRC_CUST", SRC, SCHEMA, "customer", "record_source", "MOMO_CORE/%/CUSTOMER", "load_ts"],
        ["SRC_CONT", SRC, SCHEMA, "customer_contact", "record_source", "MOMO_CORE/%/CONTACT", "load_ts"],
        ["SRC_WALL", SRC, SCHEMA, "wallet", "record_source", "MOMO_CORE/%/WALLET", "load_ts"],
        ["SRC_AGNT", SRC, SCHEMA, "agent", "record_source", "MOMO_CORE/%/AGENT", "load_ts"],
        ["SRC_TXN", SRC, SCHEMA, "transaction", "record_source", "MOMO_CORE/%/TRANSACTION", "load_ts"],
        ["SRC_CTRY", SRC, SCHEMA, "country", "record_source", "REFDATA/COUNTRY", "load_ts"],
    ],
)

# --------------------------------------------------------------------------- hubs
sheets["standard_hub"] = (
    ["Hub_Identifier", "Target_Hub_table_physical_name", "Source_Table_Identifier",
     "Source_Column_Physical_Name", "Business_Key_Physical_Name", "Target_Column_Sort_Order",
     "Target_Primary_Key_Physical_Name", "Effectivity_Satellite", "Record_Tracking_Satellite",
     "Is_Primary_Source", "Group_Name", "Notes"],
    [
        # composite business key, two sources
        ["H_CUST", "customer_h", "SRC_CUST", "country_code", "country_code", 1, "hk_customer_h", 0, 0, 1, GROUP_CUSTOMER, "composite BK (ids collide across countries)"],
        ["H_CUST", "customer_h", "SRC_CUST", "customer_id", "customer_id", 2, "hk_customer_h", 0, 0, 1, GROUP_CUSTOMER, "composite BK (ids collide across countries)"],
        ["H_CUST", "customer_h", "SRC_CONT", "country_code", "country_code", 1, "hk_customer_h", 0, 0, 0, GROUP_CUSTOMER, "second source"],
        ["H_CUST", "customer_h", "SRC_CONT", "customer_id", "customer_id", 2, "hk_customer_h", 0, 0, 0, GROUP_CUSTOMER, "second source"],
        # wallet hub with record tracking satellite
        ["H_WALL", "wallet_h", "SRC_WALL", "wallet_id", "wallet_id", 1, "hk_wallet_h", 0, 1, 1, GROUP_WALLET, "record tracking sat"],
        ["H_AGNT", "agent_h", "SRC_AGNT", "agent_code", "agent_code", 1, "hk_agent_h", 0, 0, 1, GROUP_AGENT, None],
    ],
)

# --------------------------------------------------------------------------- links
LINK_HDR = ["Link_Identifier", "Target_link_table_physical_name", "Source_Table_Identifier",
            "Source_column_physical_name", "Prejoin_Table_Identifier", "Prejoin_Table_Column_Name",
            "Prejoin_Extraction_Column_Name", "Prejoin_Target_Column_Alias", "Hub_identifier",
            "Hub_primary_key_physical_name", "Target_column_physical_name", "Target_Column_Sort_Order",
            "Target_Primary_Key_Physical_Name", "Record_Tracking_Satellite", "Group_Name", "Notes"]
sheets["standard_link"] = (
    LINK_HDR,
    [
        # composite hub key (2 columns) + simple hub key
        ["L_CW", "customer_wallet_l", "SRC_WALL", "country_code", None, None, None, None, "H_CUST", "hk_customer_h", "hk_customer_h", 1, "hk_customer_wallet_l", 0, GROUP_WALLET, "composite hub key in a link"],
        ["L_CW", "customer_wallet_l", "SRC_WALL", "customer_id", None, None, None, None, "H_CUST", "hk_customer_h", "hk_customer_h", 2, "hk_customer_wallet_l", 0, GROUP_WALLET, "composite hub key in a link"],
        ["L_CW", "customer_wallet_l", "SRC_WALL", "wallet_id", None, None, None, None, "H_WALL", "hk_wallet_h", "hk_wallet_h", 3, "hk_customer_wallet_l", 0, GROUP_WALLET, None],
    ],
)

NHL_HDR = ["NH_Link_Identifier"] + LINK_HDR[1:-1]
txn_payload = ["txn_ts_local", "txn_type", "amount", "fee", "currency", "status", "country_code"]
sheets["non_historized_link"] = (
    NHL_HDR,
    [
        # same hub twice (sender / receiver), receiver and agent may be NULL
        ["NL_TXN", "transaction_nl", "SRC_TXN", "sender_wallet_id", None, None, None, None, "H_WALL", "hk_wallet_h", "hk_sender_wallet_h", 1, "hk_transaction_nl", 0, GROUP_TXN],
        ["NL_TXN", "transaction_nl", "SRC_TXN", "receiver_wallet_id", None, None, None, None, "H_WALL", "hk_wallet_h", "hk_receiver_wallet_h", 2, "hk_transaction_nl", 0, GROUP_TXN],
        ["NL_TXN", "transaction_nl", "SRC_TXN", "agent_code", None, None, None, None, "H_AGNT", "hk_agent_h", "hk_agent_h", 3, "hk_transaction_nl", 0, GROUP_TXN],
        # dependent child key: makes the link hashkey unique per transaction
        ["NL_TXN", "transaction_nl", "SRC_TXN", "txn_id", None, None, None, None, None, None, "txn_id", 4, "hk_transaction_nl", 0, GROUP_TXN],
    ] + [
        ["NL_TXN", "transaction_nl", "SRC_TXN", col, None, None, None, None, None, None, col, 5 + i, None, 0, GROUP_TXN]
        for i, col in enumerate(txn_payload)
    ],
)

# --------------------------------------------------------------------------- satellites
SAT_HDR = ["Satellite_Identifier", "Target_Satellite_Table_Physical_Name", "Source_Table_Identifier",
           "Source_Column_Physical_Name", "Parent_Identifier", "Parent_Primary_Key_Physical_Name",
           "Target_Column_Physical_Name", "Target_Column_Sort_Order", "Group_Name", "Notes"]


def sat_rows(sid, name, src, parent, parent_pk, cols, group, note=None):
    return [[sid, name, src, c, parent, parent_pk, c, i + 1, group, note] for i, c in enumerate(cols)]


sheets["standard_satellite"] = (
    SAT_HDR,
    sat_rows("S_CID", "customer_identity_s", "SRC_CUST", "H_CUST", "hk_customer_h",
             ["first_name", "last_name", "birth_date", "gender"], GROUP_CUSTOMER, "PII split")
    + sat_rows("S_CPR", "customer_profile_s", "SRC_CUST", "H_CUST", "hk_customer_h",
               ["kyc_level", "segment", "city", "updated_at"], GROUP_CUSTOMER, "rate of change split")
    + sat_rows("S_WAL", "wallet_s", "SRC_WALL", "H_WALL", "hk_wallet_h",
               ["wallet_type", "currency", "status", "opened_at"], GROUP_WALLET)
    + sat_rows("S_AGT", "agent_s", "SRC_AGNT", "H_AGNT", "hk_agent_h",
               ["agent_name", "region", "tier"], GROUP_AGENT),
)

sheets["multiactive_satellite"] = (
    ["MA_Satellite_Identifier", "Target_Satellite_Table_Physical_Name", "Source_table_identifier",
     "Source_column_physical_name", "Parent_identifier", "Parent_primary_key_physical_name",
     "Multi_Active_Attributes", "Target_column_physical_name", "Target_Column_Sort_Order",
     "Group_Name", "note"],
    [
        ["MS_CONT", "customer_contact_ms", "SRC_CONT", "contact_value", "H_CUST", "customer_h",
         "contact_type", "contact_value", 1, GROUP_CUSTOMER, "several MSISDN / email per customer"],
    ],
)

sheets["non_historized_satellite"] = (
    ["NH_Satellite_Identifier", "Target_Satellite_Table_Physical_Name", "Source_Table_Identifier",
     "Source_Column_Physical_Name", "Parent_identifier", "Parent_Primary_Key_Physical_Name",
     "Target_Column_Physical_Name", "Group_Name"],
    [
        ["NS_TXN", "transaction_nhs", "SRC_TXN", c, "NL_TXN", "hk_transaction_nl", c, GROUP_TXN]
        for c in ["txn_type", "amount", "fee", "currency", "status"]
    ],
)

# --------------------------------------------------------------------------- reference
sheets["ref_hub"] = (
    ["Reference_Hub_Identifier", "Target_Reference_table_physical_name", "Source_Table_Identifier",
     "Source_Column_Physical_Name", "Target_Column_Sort_Order", "Note"],
    [["RH_CTRY", "country_rh", "SRC_CTRY", "country_code", 1, None]],
)
sheets["ref_sat"] = (
    ["Reference_Satellite_Identifier", "Target_Reference_table_physical_name", "Source_Table_Identifier",
     "Parent_Table_Identifier", "Source_Column_Physical_Name", "Target_Column_Sort_Order"],
    [["RS_CTRY", "country_rs", "SRC_CTRY", "RH_CTRY", c, i + 1]
     for i, c in enumerate(["country_name", "currency", "utc_offset_hours"])],
)
sheets["ref_table"] = (
    ["Reference_Table_Identifier", "Target_Reference_table_physical_name", "Referenced_Hub",
     "Referenced_Satellite", "Included_Columns", "Excluded_Columns", "Historized", "Group_Name"],
    [["RT_CTRY", "country_r", "RH_CTRY", "RS_CTRY", None, None, "latest", GROUP_REF]],
)

# --------------------------------------------------------------------------- PIT
sheets["pit"] = (
    ["Pit_Identifier", "Pit_Physical_Table_Name", "Tracked_Entity", "Satellite_Identifiers",
     "Snapshot_Model_Name", "Snapshot_Trigger_Column", "Dimension_Key_Name", "Group_Name"],
    [["P_CUST", "customer_bp", "H_CUST", "S_CID, S_CPR", "control_snap_v1", "is_active",
      "hk_customer_d", GROUP_CUSTOMER]],
)


def main() -> None:
    wb = Workbook()
    wb.remove(wb.active)
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill("solid", fgColor="1F4E79")
    for name, (header, rows) in sheets.items():
        ws = wb.create_sheet(name)
        ws.append(header)
        for cell in ws[1]:
            cell.font, cell.fill = header_font, header_fill
        for r in rows:
            ws.append(r)
        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width = max(
                12, min(45, max(len(str(c.value or "")) for c in col) + 2))
        ws.freeze_panes = "A2"
    wb.save(OUT)
    print(f"wrote {OUT} ({', '.join(f'{n}={len(r)}' for n, (_, r) in sheets.items())})")


if __name__ == "__main__":
    main()
