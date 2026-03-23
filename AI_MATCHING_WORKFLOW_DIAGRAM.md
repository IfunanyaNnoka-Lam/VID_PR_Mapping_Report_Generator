# AI Matching Workflow

## Integrated Workflow (Automatic)

```
┌─────────────────────────────────────────────────────────────────┐
│  START: py vidPRextract.py                                      │
└────────────────────┬────────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────────┐
│  STEP 1: Load VID Lists                                         │
│  ├─ vidList.txt (VIDs) → notMappedVidList[]                     │
│  ├─ COList.txt (ConfigOptions) → notMappedCOList[]              │
│  └─ CVList.txt (ConfigVariables) → notMappedCVList[]            │
└────────────────────┬────────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────────┐
│  STEP 2: Rule-Based Matching                                    │
│  ├─ CO: Exact match only (from Config.txt files)                │
│  ├─ CV: Exact → cv_partial → longest substring (case-insen.)    │
│  └─ VID: Partial match (excluding module types)                 │
└────────────────────┬────────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────────┐
│  STEP 3: Generate Initial CSV                                   │
│  Output_PR_Map.csv with columns:                                │
│  [VID Name | Match | PR Name | Data Type]                       │
│                                                                  │
│  Data Type: CO, CV, or VID                                      │
└────────────────────┬────────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────────┐
│  STEP 4: Count Unmatched & Apply Exclusions                     │
│                                                                  │
│  Unmatched = rows where "PR Name" is empty                      │
│                                                                  │
│  Exclude from AI matching if:                                   │
│    Data Type == "CO" AND VID Name contains:                     │
│      ├─ ECATDevice_                                             │
│      ├─ ExpirationDate                                          │
│      ├─ EthernetAddress                                         │
│      ├─ FabHostIPAddress                                        │
│      ├─ UniqueID                                                │
│      └─ ImageVersion                                            │
│                                                                  │
│  AI-Eligible = Unmatched - Excluded                             │
└────────────────────┬────────────────────────────────────────────┘
                     │
                     ▼
                ┌────┴────┐
                │ Any AI- │
                │Eligible?│
                └────┬────┘
                     │
        ┌────────────┼────────────┐
        │ No         │ Yes        │
        ▼            ▼            │
  ┌─────────┐  ┌──────────────┐  │
  │  SKIP   │  │ STEP 5: AI   │  │
  │   AI    │  │  Matching    │  │
  └─────────┘  └──────┬───────┘  │
        │             │           │
        │             ▼           │
        │  ┌──────────────────────────────────────────────────────┐
        │  │  For each AI-eligible unmatched VID:                 │
        │  │  1. Fetch PR details from iPLM (title, desc, etc.)   │
        │  │  2. Find similar matched VIDs                        │
        │  │  3. Analyze VID category (RF, Temp, Pressure, etc.)  │
        │  │  4. Call Azure OpenAI GPT-4o                         │
        │  │     ├─ Retry up to 5 times (exponential backoff)     │
        │  │     └─ 0.5s delay between calls (rate limiting)      │
        │  │  5. Get suggestion with confidence score              │
        │  │  6. Save progress every 50 VIDs                      │
        │  └──────────────────┬───────────────────────────────────┘
        │                     │
        │                     ▼
        │  ┌──────────────────────────────────────────────────────┐
        │  │  STEP 6: Generate Enhanced Output                    │
        │  │  Output_PR_Map_AI_Enhanced.csv with columns:         │
        │  │  [VID Name | Match | PR Name | Data Type |           │
        │  │   AI Suggested PR | AI Confidence | AI Reasoning]    │
        │  │                                                       │
        │  │  AI_iPLM_Matching_Report.txt:                        │
        │  │  ├─ High confidence matches (≥80%)                   │
        │  │  ├─ Medium confidence matches (60-79%)               │
        │  │  └─ Detailed reasoning for each                      │
        │  └──────────────────┬───────────────────────────────────┘
        │                     │
        └─────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────────┐
│  END: Review Results                                            │
│  ├─ Rule-based matches in Output_PR_Map.csv                     │
│  ├─ AI suggestions in Output_PR_Map_AI_Enhanced.csv             │
│  └─ Detailed report in AI_iPLM_Matching_Report.txt              │
└─────────────────────────────────────────────────────────────────┘
```

## Data Type Flow

```
OCC Excel File
      │
      ├─ Cell E1: "Return to VIDs" ──────────► vidList.txt ─► Data Type: VID
      │
      ├─ Cell E1: "Return to ConfigOption" ──► COList.txt ──► Data Type: CO
      │                                                           │
      │                                                           ▼
      │                                               ┌───────────────────────┐
      │                                               │ CO Exclusion Check:   │
      │                                               │ ├─ ECATDevice_        │
      │                                               │ ├─ ExpirationDate     │
      │                                               │ ├─ EthernetAddress    │
      │                                               │ ├─ FabHostIPAddress   │
      │                                               │ ├─ UniqueID           │
      │                                               │ └─ ImageVersion       │
      │                                               └───────────┬───────────┘
      │                                                           │
      │                                                           ▼
      │                                                   Skip AI Matching
      │
      └─ Cell E1: Other ─────────────────────► CVList.txt ─► Data Type: CV
```

## Matching Strategy by Type

```
┌─────────────┬──────────────────────┬─────────────────────────────────────┐
│  Data Type  │  Matching Strategy   │  Example                            │
├─────────────┼──────────────────────┼─────────────────────────────────────┤
│             │                      │                                     │
│     CO      │  1. Exact match only │  "BiasRFPower" matches              │
│ ConfigOpt   │     from Config.txt  │  "BiasRFPower" in Config.txt        │
│             │                      │                                     │
│             │  ⚠ EXCLUSIONS:       │  "EthernetAddress" → Skip AI        │
│             │    Skip if contains  │  "ExpirationDate" → Skip AI         │
│             │    system terms      │                                     │
├─────────────┼──────────────────────┼─────────────────────────────────────┤
│             │                      │                                     │
│     CV      │  1. Exact match      │  "RFFrequency" == "RFFrequency"     │
│ ConfigVar   │  2. CV partial       │  "BiasRFFrequency" has "RFFrequency"│
│             │  3. Longest substr   │  "FrequencyPreset" ⊆ added lines    │
│             │     (case-insens.)   │                                     │
│             │                      │                                     │
├─────────────┼──────────────────────┼─────────────────────────────────────┤
│             │                      │                                     │
│    VID      │  1. Partial match    │  "WaferChuckTemp" ⊂ "PM1WaferChuck  │
│   VID       │     (substring)      │   TempSetpoint"                     │
│             │                      │                                     │
│             │  ⚠ EXCLUDE if VID    │  "PM1LoadLock" has module "PM1"     │
│             │    matches module    │  → Skip partial match               │
│             │    type              │                                     │
│             │                      │                                     │
└─────────────┴──────────────────────┴─────────────────────────────────────┘
```

## AI Matching Decision Tree

```
                        Unmatched VID
                             │
                             ▼
                    ┌────────────────┐
                    │  Data Type?    │
                    └────────┬───────┘
                             │
        ┌────────────────────┼────────────────────┐
        ▼                    ▼                    ▼
    ┌──────┐           ┌──────┐             ┌──────┐
    │  CO  │           │  CV  │             │ VID  │
    └───┬──┘           └───┬──┘             └───┬──┘
        │                  │                    │
        ▼                  │                    │
  ┌─────────────┐          │                    │
  │ Contains    │          │                    │
  │ exclusion   │          │                    │
  │ term?       │          │                    │
  └──┬──────┬───┘          │                    │
     │ Yes  │ No           │                    │
     ▼      │              │                    │
  ┌──────┐  │              │                    │
  │ SKIP │  │              │                    │
  │  AI  │  │              │                    │
  └──────┘  │              │                    │
            │              │                    │
            └──────────────┴────────────────────┘
                           │
                           ▼
                    ┌──────────────┐
                    │  Run AI      │
                    │  Matching    │
                    └──────┬───────┘
                           │
                           ▼
                  ┌────────────────┐
                  │ Confidence     │
                  │   Score        │
                  └────────┬───────┘
                           │
        ┌──────────────────┼──────────────────┐
        │                  │                  │
        ▼                  ▼                  ▼
   ┌────────┐         ┌────────┐        ┌────────┐
   │ ≥80%   │         │ 60-79% │        │ <60%   │
   │ HIGH   │         │ MEDIUM │        │ LOW    │
   └────┬───┘         └────┬───┘        └────┬───┘
        │                  │                  │
        ▼                  ▼                  ▼
   Accept            Review Manually      Reject
```

## ConfigOption Exclusion Logic

```
┌──────────────────────────────────────────────────────────────────┐
│  ConfigOption (CO) Exclusion Terms                               │
│  (System-specific, environment-dependent - Not PR-related)       │
├──────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ECATDevice_*           → ECAT hardware device identifiers       │
│  ExpirationDate         → Certificate/license expiration dates   │
│  EthernetAddress        → MAC addresses (hardware-specific)      │
│  FabHostIPAddress       → Factory host IP addresses              │
│  UniqueID               → System unique identifiers              │
│  ImageVersion           → Software version strings               │
│                                                                  │
│  ⚠ These NEVER get AI-matched because:                          │
│    - They're system/environment-specific                         │
│    - Not controlled by PRs                                       │
│    - Would waste AI quota                                        │
│    - No relevant PR to match anyway                              │
│                                                                  │
└──────────────────────────────────────────────────────────────────┘

Example:
┌─────────────────────────┬──────────┬─────────┬───────────────────┐
│ VID Name                │ Data Type│ PR Name │ AI Match?         │
├─────────────────────────┼──────────┼─────────┼───────────────────┤
│ PM1EthernetAddress      │ CO       │ (empty) │ ✗ EXCLUDED        │
│ PM2ExpirationDate       │ CO       │ (empty) │ ✗ EXCLUDED        │
│ FabHostIPAddress        │ CO       │ (empty) │ ✗ EXCLUDED        │
│ BiasRFPowerSetpoint     │ CO       │ (empty) │ ✓ AI-Eligible     │
│ RFFrequencyPreset       │ CV       │ (empty) │ ✓ AI-Eligible     │
│ WaferChuckTemp          │ VID      │ (empty) │ ✓ AI-Eligible     │
└─────────────────────────┴──────────┴─────────┴───────────────────┘
```

## File Outputs

```
vidPRextract.py execution
        │
        ├─ Output_PR_Map.csv ───────────────► [VID Name | Match | PR Name | Data Type]
        │                                      │
        │                                      └─ Used as input for AI matching
        │
        └─ If AI-eligible unmatched VIDs exist:
                │
                ├─ Output_PR_Map_AI_Enhanced.csv ─► [... | AI Suggested PR | AI Confidence | AI Reasoning]
                │                                    │
                │                                    └─ Review this file for suggestions
                │
                └─ AI_iPLM_Matching_Report.txt ─────► Detailed report:
                                                      ├─ VID categorization
                                                      ├─ Similar VIDs found
                                                      ├─ PR context used
                                                      ├─ Confidence explanation
                                                      └─ Alternative suggestions
```
