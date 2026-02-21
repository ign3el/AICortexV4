import pandas as pd
import xlsxwriter
from datetime import datetime

# Define file name
file_name = "Honeywell_RTLS_T1_Diagnostics.xlsx"

# --------------------------------------------------------------------------------
# SHEET 1: START_HERE_Triage
# --------------------------------------------------------------------------------
triage_data = [
    {
        "Reported Symptom (User Language)": "Single tag not showing up on map",
        "Scope": "Single Asset",
        "First Question T1 Must Ask": "Has the tag been activated with a 30-second hold?",
        "If YES -> Diagnostic Path ID": "DP-TAG-01",
        "If NO -> Diagnostic Path ID": "DP-TAG-00",
        "Primary Suspect System": "Tag",
        "Can T1 Fully Resolve?": "Yes"
    },
    {
        "Reported Symptom (User Language)": "Asset showing in wrong location (e.g. Next room over)",
        "Scope": "Single Asset",
        "First Question T1 Must Ask": "Is the map alignment correct for other assets in that area?",
        "If YES -> Diagnostic Path ID": "DP-LOC-01",
        "If NO -> Diagnostic Path ID": "DP-MAP-01",
        "Primary Suspect System": "Wi-Fi",
        "Can T1 Fully Resolve?": "Conditional"
    },
    {
        "Reported Symptom (User Language)": "Entire floor not showing assets",
        "Scope": "Floor",
        "First Question T1 Must Ask": "Are Core services running (GMS, Streaming)?",
        "If YES -> Diagnostic Path ID": "DP-SYS-01",
        "If NO -> Diagnostic Path ID": "DP-CORE-01",
        "Primary Suspect System": "Core",
        "Can T1 Fully Resolve?": "No"
    },
    {
        "Reported Symptom (User Language)": "Map looks misaligned / offset from floor plan",
        "Scope": "Floor",
        "First Question T1 Must Ask": "Does Activate map look identical to Cisco Spaces map (ask user)?",
        "If YES -> Diagnostic Path ID": "DP-MAP-02",
        "If NO -> Diagnostic Path ID": "DP-MAP-01",
        "Primary Suspect System": "Activate",
        "Can T1 Fully Resolve?": "Yes"
    },
     {
        "Reported Symptom (User Language)": "Tag battery low warning",
        "Scope": "Single Asset",
        "First Question T1 Must Ask": "Is the tag physically accessible?",
        "If YES -> Diagnostic Path ID": "DP-TAG-02",
        "If NO -> Diagnostic Path ID": "KB-PENDING",
        "Primary Suspect System": "Tag",
        "Can T1 Fully Resolve?": "Yes"
    }
]

df_triage = pd.DataFrame(triage_data)

# --------------------------------------------------------------------------------
# SHEET 2: Diagnostic_Playbooks
# --------------------------------------------------------------------------------
# Logic derived from training:
# - Check Core for "Local Streaming" -> "Show all streams" -> IP:Port match.
# - Check Sync Status in Activate.
# - Do NOT log into Cisco.
playbook_data = [
    {
        "Diagnostic Path ID": "DP-TAG-00",
        "Root Cause Category": "Process / Training",
        "Applies When": "User reports tag not seeing, admits no activation performed.",
        "Step 1 - Where to Check": "Physical Tag",
        "Step 1 - Expected Result": "Tag LED flashes when button pressed (if applicable) or Activation steps follow.",
        "If NOT Expected - What To Do Next": "Perform Standard Tag Activation (Sheet 5)",
        "Step 2 - Cross-Check": "Activate -> Asset View",
        "Physical Check Required?": "Yes",
        "Corrective Action": "Peel sticker, hold 30s face up.",
        "Verification Step": "Check Activate for 'Last Seen' update < 5 mins.",
        "HARD Escalation Trigger": "Tag physically damaged or won't activate."
    },
    {
        "Diagnostic Path ID": "DP-TAG-01",
        "Root Cause Category": "Tag / Core Ingest",
        "Applies When": "Tag activated but not on map.",
        "Step 1 - Where to Check": "Core Server (051) -> Local Streaming Client",
        "Step 1 - Expected Result": "Tag ID appears in 'Active Tags' list.",
        "If NOT Expected - What To Do Next": "Check battery / Replace Tag.",
        "Step 2 - Cross-Check": "Activate -> Assets -> Search Tag ID",
        "Physical Check Required?": "No",
        "Corrective Action": "If in Core but not Activate: Check 'Show all streams' IP/Port settings.",
        "Verification Step": "Verify Tag ID in both Core and Activate.",
        "HARD Escalation Trigger": "Tag in Core, Stream Settings Correct, NOT in Activate."
    },
    {
        "Diagnostic Path ID": "DP-MAP-01",
        "Root Cause Category": "Map Sync / Cisco Integration",
        "Applies When": "Map offset or missing assets due to misalignment.",
        "Step 1 - Where to Check": "Activate -> Systems -> Map Sync",
        "Step 1 - Expected Result": "Last Sync successfully completed.",
        "If NOT Expected - What To Do Next": "Click 'Perform Sync'.",
        "Step 2 - Cross-Check": "Compare Activate Map vs User description.",
        "Physical Check Required?": "No",
        "Corrective Action": "Re-sync map data from Cisco (One-way pull).",
        "Verification Step": "Refresh map after sync completes.",
        "HARD Escalation Trigger": "Sync fails repeatedly or map remains misaligned after sync."
    },
    {
        "Diagnostic Path ID": "DP-SYS-01",
        "Root Cause Category": "Core Service Failure",
        "Applies When": "Multiple assets/floors not updating.",
        "Step 1 - Where to Check": "Core Server (051) -> Dashboard",
        "Step 1 - Expected Result": "All 5 Services (GMS, Streaming, Location, Paging, Connector) are GREEN/Running.",
        "If NOT Expected - What To Do Next": "Escalate to T2 immediately.",
        "Step 2 - Cross-Check": "N/A",
        "Physical Check Required?": "No",
        "Corrective Action": "None. T1 cannot restart Core services.",
        "Verification Step": "N/A",
        "HARD Escalation Trigger": "Any Core Service is RED/Stopped."
    },
    {
        "Diagnostic Path ID": "DP-TAG-02",
        "Root Cause Category": "Hardware / Battery",
        "Applies When": "Low Battery Indication.",
        "Step 1 - Where to Check": "Physical Tag",
        "Step 1 - Expected Result": "Battery replaceable.",
        "If NOT Expected - What To Do Next": "Replace entire tag if sealed.",
        "Step 2 - Cross-Check": "Activate -> Asset Details -> Battery Status",
        "Physical Check Required?": "Yes",
        "Corrective Action": "Replace Battery (Sheet 5).",
        "Verification Step": "Battery Status updates to 'Good' in Activate.",
        "HARD Escalation Trigger": "New battery drains immediately (Hardware fault)."
    }
]
df_playbook = pd.DataFrame(playbook_data)

# --------------------------------------------------------------------------------
# SHEET 3: T1_Guardrails_DO_NOT_TOUCH
# --------------------------------------------------------------------------------
guardrails_data = [
    {
        "System Area": "Cisco DNA Spaces / Cisco Prime",
        "Action T1 Must NOT Perform": "Log in, modify maps, or change API keys.",
        "Why This Is Dangerous": "Owned by IT/Networking. Changes break the 'Single Source of Truth' for maps.",
        "Who Owns This Action": "CCAD IT / Network Team"
    },
    {
        "System Area": "Core Server (051) Services",
        "Action T1 Must NOT Perform": "Restart Services (GMS, Location, Streaming, etc.)",
        "Why This Is Dangerous": "Can cause system-wide data loss or corruption if done improperly.",
        "Who Owns This Action": "Tier 2 / Honeywell R&D"
    },
    {
        "System Area": "Activate Map Placement",
        "Action T1 Must NOT Perform": "Manually drag/drop map images to realign.",
        "Why This Is Dangerous": "Breaks the XY coordinate translation from Cisco. Must use 'Sync'.",
        "Who Owns This Action": "Automated Sync (T1 triggers Sync only)"
    },
    {
        "System Area": "Core Server Config",
        "Action T1 Must NOT Perform": "Change IP/Port in Local Streaming Client.",
        "Why This Is Dangerous": "Disconnects Core from Activate entirely.",
        "Who Owns This Action": "Tier 2"
    }
]
df_guardrails = pd.DataFrame(guardrails_data)

# --------------------------------------------------------------------------------
# SHEET 4: System_Mental_Model
# --------------------------------------------------------------------------------
model_data = [
    {
        "Concept": "Data Flow Direction",
        "Clear Operational Explanation": "Tag -> Star (Wi-Fi) -> Core Server (051) -> Activate. Data flows one way."
    },
    {
        "Concept": "The Role of Cisco Spaces",
        "Clear Operational Explanation": "Provides the MAPS and the raw XY coordinates. Honeywell Core 'hears' the tags via Cisco network but relies on Cisco for map boundaries."
    },
    {
        "Concept": "\"Last Seen\" Timeouts",
        "Clear Operational Explanation": "Map removes tag after 60 minutes of silence. Monitor removes tag after 240 minutes. If tag disappears, it hasn't communicated in 1 hour."
    },
    {
        "Concept": "Core Server (051)",
        "Clear Operational Explanation": "This is the PRODUCTION server. Do not touch Test environments."
    },
    {
        "Concept": "Map Sync",
        "Clear Operational Explanation": "Activate does not store maps permanently; it mirrors Cisco Spaces. If Cisco changes, Activate must be Synced."
    }
]
df_model = pd.DataFrame(model_data)

# --------------------------------------------------------------------------------
# SHEET 5: Standard_T1_Fixes_and_Verification
# --------------------------------------------------------------------------------
fixes_data = [
    {
        "Fix Type": "Tag Activation",
        "Exact Step-by-Step Procedure": "1. Peel label. 2. Hold tag with logo facing up. 3. Wait 30 seconds. 4. Watch for LED flash (if applicable).",
        "Verification Checklist": "Check Activate 'Assets' view. Last Seen should update to 'Just now'."
    },
    {
        "Fix Type": "Battery Replacement",
        "Exact Step-by-Step Procedure": "1. Remove tag. 2. Clean surface (Alcohol). 3. Replace CR2450/Coin cell. 4. Apply new adhesive.",
        "Verification Checklist": "Verify Battery Status in Activate is Green/Good."
    },
    {
        "Fix Type": "Map Resync",
        "Exact Step-by-Step Procedure": "1. Go to Activate -> Systems -> Map Sync. 2. Find the specific floor map. 3. Click 'Perform Sync'. 4. Wait for 'Completed' status.",
        "Verification Checklist": "Map alignment corrects. Missing assets reappear."
    },
    {
        "Fix Type": "Asset Attribute Update",
        "Exact Step-by-Step Procedure": "1. Activate -> Assets -> Edit. 2. Update Name/Category. 3. Save.",
        "Verification Checklist": "Search asset by new name returns correct result."
    }
]
df_fixes = pd.DataFrame(fixes_data)

# --------------------------------------------------------------------------------
# SHEET 6: KB_New_Issues_Pending (Template)
# --------------------------------------------------------------------------------
kb_pending_columns = [
    "Date Identified", "Reported Symptom (User Language)", "Scope", 
    "Observed Behavior", "Suspected Root Cause", "Evidence Collected", 
    "Proposed Diagnostic Path (Optional)", "Status", "Added By"
]
df_kb_pending = pd.DataFrame(columns=kb_pending_columns)

# --------------------------------------------------------------------------------
# SHEET 7: KB_Validated_Extensions (Template)
# --------------------------------------------------------------------------------
kb_validated_columns = [
    "KB Entry ID", "Source", "Linked Diagnostic Path ID", "New Symptom Added to Triage?",
    "Diagnostic Steps (Condensed)", "Verification Method", "Escalation Notes",
    "Effective From", "Approved By", "Version"
]
df_kb_validated = pd.DataFrame(columns=kb_validated_columns)

# --------------------------------------------------------------------------------
# Generate Excel File
# --------------------------------------------------------------------------------
with pd.ExcelWriter(file_name, engine='xlsxwriter') as writer:
    # Write each dataframe to a specific sheet
    df_triage.to_excel(writer, sheet_name='START_HERE_Triage', index=False)
    df_playbook.to_excel(writer, sheet_name='Diagnostic_Playbooks', index=False)
    df_guardrails.to_excel(writer, sheet_name='T1_Guardrails_DO_NOT_TOUCH', index=False)
    df_model.to_excel(writer, sheet_name='System_Mental_Model', index=False)
    df_fixes.to_excel(writer, sheet_name='Standard_T1_Fixes_Verify', index=False) # Shortened name to fit limit
    df_kb_pending.to_excel(writer, sheet_name='KB_New_Issues_Pending', index=False)
    df_kb_validated.to_excel(writer, sheet_name='KB_Validated_Extensions', index=False)

    # Apply formatting
    workbook = writer.book
    
    # Formats
    header_fmt = workbook.add_format({'bold': True, 'bg_color': '#D9E1F2', 'border': 1})
    wrap_fmt = workbook.add_format({'text_wrap': True, 'valign': 'top'})
    
    # Loop through worksheets to apply formatting
    for sheet_name in writer.sheets:
        worksheet = writer.sheets[sheet_name]
        df = writer.sheets[sheet_name].name # just getting reference, not used directly in loop logic for df access
        
        # Get the dataframe for this sheet to know column widths
        if sheet_name == 'START_HERE_Triage': current_df = df_triage
        elif sheet_name == 'Diagnostic_Playbooks': current_df = df_playbook
        elif sheet_name == 'T1_Guardrails_DO_NOT_TOUCH': current_df = df_guardrails
        elif sheet_name == 'System_Mental_Model': current_df = df_model
        elif sheet_name == 'Standard_T1_Fixes_Verify': current_df = df_fixes
        elif sheet_name == 'KB_New_Issues_Pending': current_df = df_kb_pending
        elif sheet_name == 'KB_Validated_Extensions': current_df = df_kb_validated
        
        # Set column width and wrap
        for idx, col in enumerate(current_df.columns):
            worksheet.set_column(idx, idx, 30, wrap_fmt)
            
        # Freeze top row
        worksheet.freeze_panes(1, 0)

print(f"Successfully generated {file_name}")
