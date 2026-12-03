# UMAPE Protocol - Detailed Diagrams & Visual Specifications

## 1. System Architecture Diagram

```
                        ┌─────────────────────┐
                        │  Trusted Authority  │
                        │      (TA)           │
                        │  s (private key)    │
                        │  S=s·G (public)     │
                        └──────────┬──────────┘
                                   │
                      ┌────────────┼────────────┐
                      │            │            │
              Setup Parameters     │       Registration
              {p, Gr, G, S, h()}   │      Parameters
                      │            │            │
        ┌─────────────▼──────┐    │    ┌────────▼─────────┐
        │  RSU (R_j) - Edge  │    │    │  Vehicle (V_i)   │
        │  Node              │    │    │  OBU equipped    │
        │  Stored: {A₁, b}   │    │    │  Stored: {c,A₄}  │
        │                    │    │    │                   │
        │  ◀─────────────────┼────┤    │                   │
        │  Authenticates     │    │    │  Requests Auth   │
        │  UAVs & Vehicles   │    │    │  via UAV ────────┐
        │                    │    │    │                   │
        └──────────┬─────────┘    │    └────────┬──────────┘
                   │              │             │
                   │   ┌──────────▼──────────┐  │
                   │   │   UAV (U_k)         │  │
                   │   │   Aerial Coverage   │  │
                   │   │   Stored:{A₂,A₃,b}  │  │
                   │   │                      │  │
                   │   │  ◀──────────────────┘
                   │   │  Routes auth msgs
                   │   │  between V_i-R_j
                   │   │
                   └───┘  Verifies & 
                       Authenticates
                       all entities
```

---

## 2. Complete 5-Step Authentication Flow

```
╔════════════════╗          ╔════════════╗          ╔════════════╗
║  Vehicle V_i   ║          │   UAV U_k  │          │  RSU R_j   │
║   {c, A₄}      ║          │ {A₂,A₃,b}  │          │  {A₁, b}   │
╚════════════════╝          ╚════════════╝          ╚════════════╝
        │                           │                      │
        │  T₁: Generate a₁          │                      │
        ├──────────────────────────▶│  STEP 1              │
        │                           │                      │
        │   M₁={AV₁,AV₂,AV₃,T₁}    │                      │
        │                           │  ✓ Verify: AV₃·G=   │
        │                           │    AV₂·AV₁+A₃       │
        │                           │  ✓ V_i authenticated │
        │                           │                      │
        │                           │  T₂: Generate a₂    │
        │                           ├─────────────────────▶│  STEP 2
        │                           │                      │
        │                           │  M₂={AV₁,AU₁,       │
        │                           │      AU₂,AU₃,T₂}    │
        │                           │                      │  ✓ Verify timestamp
        │                           │                      │  ✓ Extract UID_k
        │                           │                      │  ✓ Verify: AU₃=
        │                           │                      │    h(A'₂||b||T₂)
        │                           │                      │  ✓ U_k authenticated
        │                           │                      │
        │                           │                      │  T₃: Generate a₃
        │                           │◀─────────────────────┤  STEP 3
        │                           │                      │
        │                           │  M₃={AR₁,AR₃,       │
        │                           │      AR₄,T₃}        │
        │                           │                      │
        │  ✓ Verify timestamp      │                      │
        │  ✓ Verify: AR₃=          │                      │
        │    h(UID_k||AR'₂||T₃)    │                      │
        │  ✓ Compute SK_U          │                      │
        │◀──────────────────────────┤  STEP 4             │
        │                           │                      │
        │  M₄={AR₁,AU₁,AU₄,T₄}    │                      │
        │                           │                      │
        │  ✓ Verify timestamp      │                      │
        │  ✓ Compute SK_V          │                      │
        │  ✓ Verify: AU₄=          │  STEP 5             │
        │    h(SK_V||UID_k||T₄)   │                      │
        │  ✓ U_k authenticated     │                      │
        │                           │                      │
        │  ═════════════════════════════════════════════  │
        │      MUTUAL AUTHENTICATION ACHIEVED              │
        │      Session Key: SK_U = SK_V                    │
        │  ═════════════════════════════════════════════  │
```

---

## 3. Data Structure Definitions

### 3.1 System Parameters (Setup Phase)

```
System Parameters: parm = {p, Gr, G, S, h(·)}

┌─ p     (256 bits)   - Prime field modulus
├─ Gr    (256 bits)   - Group order
├─ G     (512 bits)   - Generator/base point (uncompressed: 65 bytes)
├─ S     (512 bits)   - TA public key S = s·G
└─ h(·)  (Variable)   - SHA-256 hash function
```

### 3.2 Vehicle Registration Data

```
Vehicle V_i:
├─ Public:
│  ├─ VID_i    (160 bits) - Vehicle identity
│  └─ VPW_i    (Variable) - Vehicle password
│
├─ Stored at Vehicle:
│  ├─ c        (256 bits) - Random scalar (long-term secret)
│  └─ A₄       (256 bits) - h(VID_i || VPW_i || s)
│
└─ Registered with TA:
   └─ A₃       (512 bits) - c·G (sent to UAV)
```

### 3.3 UAV Registration Data

```
UAV U_k:
├─ Public:
│  └─ UID_k    (160 bits) - UAV identity
│
├─ Stored at UAV:
│  ├─ A₂       (256 bits) - h(UID_k || A₁ || b)
│  ├─ A₃       (512 bits) - c·G (from Vehicle reg)
│  └─ b        (256 bits) - Random scalar (long-term secret)
│
└─ Registered with TA:
   └─ [UID_k to RSU]
```

### 3.4 RSU Registration Data

```
RSU R_j:
├─ Public:
│  └─ RID_j    (160 bits) - RSU identity
│
├─ Stored at RSU:
│  ├─ A₁       (256 bits) - h(s || RID_j || a)
│  └─ b        (256 bits) - Random scalar (from UAV reg)
│
└─ Registered with TA
```

---

## 4. Message Format Specifications

### Message 1: Vehicle → UAV

```
M₁ = {AV₁, AV₂, AV₃, T₁}

┌──────────────────────────────────────────┐
│ Field      │ Size     │ Format     │ Type │
├────────────┼──────────┼────────────┼──────┤
│ AV₁        │ 320 bits │ ECC point  │ DER  │
│ AV₂        │ 160 bits │ Hash       │ Hex  │
│ AV₃        │ 160 bits │ Scalar     │ Hex  │
│ T₁         │ 32 bits  │ Timestamp  │ Unix │
├────────────┼──────────┼────────────┼──────┤
│ Total      │ 832 bits (104 bytes)         │
└──────────────────────────────────────────┘

Computation:
  AV₁ = a₁·G              (ECC scalar multiplication)
  AV₂ = h(A₄ || UID_k || T₁)  (SHA-256 hash)
  AV₃ = AV₂·a₁ + c        (ECC operations)
```

### Message 2: UAV → RSU

```
M₂ = {AV₁, AU₁, AU₂, AU₃, T₂}

┌──────────────────────────────────────────┐
│ Field      │ Size     │ Format     │ Type │
├────────────┼──────────┼────────────┼──────┤
│ AV₁        │ 320 bits │ ECC point  │ DER  │
│ AU₁        │ 320 bits │ ECC point  │ DER  │
│ AU₂        │ 160 bits │ XOR result │ Hex  │
│ AU₃        │ 160 bits │ Hash       │ Hex  │
│ T₂         │ 32 bits  │ Timestamp  │ Unix │
├────────────┼──────────┼────────────┼──────┤
│ Total      │ 992 bits (124 bytes)        │
└──────────────────────────────────────────┘

Computation:
  AU₁ = a₂·G              (ECC scalar multiplication)
  AU₂ = UID_k ⊕ b        (Bitwise XOR)
  AU₃ = h(A₂ || b || T₂) (SHA-256 hash)
```

### Message 3: RSU → UAV

```
M₃ = {AR₁, AR₃, AR₄, T₃}

┌──────────────────────────────────────────┐
│ Field      │ Size     │ Format     │ Type │
├────────────┼──────────┼────────────┼──────┤
│ AR₁        │ 320 bits │ ECC point  │ DER  │
│ AR₃        │ 160 bits │ Hash       │ Hex  │
│ AR₄        │ 320 bits │ ECC point  │ DER  │
│ T₃         │ 32 bits  │ Timestamp  │ Unix │
├────────────┼──────────┼────────────┼──────┤
│ Total      │ 832 bits (104 bytes)        │
└──────────────────────────────────────────┘

Computation:
  AR₁ = a₃·G              (ECC scalar multiplication)
  AR₃ = h(UID_k || AR₂ || T₃)  (SHA-256 hash, AR₂ = a₃·AU₁)
  AR₄ = a₃·AV₁           (ECC point multiplication)
```

### Message 4: UAV → Vehicle

```
M₄ = {AR₁, AU₁, AU₄, T₄}

┌──────────────────────────────────────────┐
│ Field      │ Size     │ Format     │ Type │
├────────────┼──────────┼────────────┼──────┤
│ AR₁        │ 320 bits │ ECC point  │ DER  │
│ AU₁        │ 320 bits │ ECC point  │ DER  │
│ AU₄        │ 160 bits │ Hash       │ Hex  │
│ T₄         │ 32 bits  │ Timestamp  │ Unix │
├────────────┼──────────┼────────────┼──────┤
│ Total      │ 832 bits (104 bytes)        │
└──────────────────────────────────────────┘

Computation:
  AU₄ = h(SK_U || UID_k || T₄)
        where SK_U = h(UID_k || a₂·AV₁ || AR₄)
```

---

## 5. Verification Check Flow Diagram

```
STEP 1: Vehicle → UAV
        ├─ Generate a₁ ∈ F*ₚ
        ├─ Compute AV₁ = a₁·G
        ├─ Compute AV₂ = h(A₄ || UID_k || T₁)
        ├─ Compute AV₃ = AV₂·a₁ + c
        └─ Send M₁ = {AV₁, AV₂, AV₃, T₁}

STEP 2: UAV Receives M₁
        ├─ Verify T₁ timestamp freshness ✓
        ├─ Verify AV₃·G ?= AV₂·AV₁ + A₃
        │  └─ Passes → V_i authenticated ✓
        │  └─ Fails → Terminate ✗
        ├─ Generate a₂ ∈ F*ₚ
        ├─ Compute AU₁ = a₂·G
        ├─ Compute AU₂ = UID_k ⊕ b
        ├─ Compute AU₃ = h(A₂ || b || T₂)
        └─ Forward M₂ = {AV₁, AU₁, AU₂, AU₃, T₂}

STEP 3: RSU Receives M₂
        ├─ Verify T₂ timestamp freshness ✓
        ├─ Extract UID_k = AU₂ ⊕ b
        ├─ Compute A'₂ = h(UID_k || A₁ || b)
        ├─ Verify AU₃ ?= h(A'₂ || b || T₂)
        │  └─ Passes → U_k authenticated ✓
        │  └─ Fails → Terminate ✗
        ├─ Generate a₃ ∈ F*ₚ
        ├─ Compute AR₁ = a₃·G
        ├─ Compute AR₂ = a₃·AU₁
        ├─ Compute AR₃ = h(UID_k || AR₂ || T₃)
        ├─ Compute AR₄ = a₃·AV₁
        └─ Send M₃ = {AR₁, AR₃, AR₄, T₃}

STEP 4: UAV Receives M₃
        ├─ Verify T₃ timestamp freshness ✓
        ├─ Compute AR'₂ = a₂·AR₁
        ├─ Verify AR₃ ?= h(UID_k || AR'₂ || T₃)
        │  └─ Passes → R_j authenticated ✓
        │  └─ Fails → Terminate ✗
        ├─ Compute SK_U = h(UID_k || a₂·AV₁ || AR₄)
        ├─ Compute AU₄ = h(SK_U || UID_k || T₄)
        └─ Send M₄ = {AR₁, AU₁, AU₄, T₄}

STEP 5: Vehicle Receives M₄
        ├─ Verify T₄ timestamp freshness ✓
        ├─ Compute AR'₄ = a₁·AR₁
        ├─ Compute SK_V = h(UID_k || a₁·AU₁ || AR'₄)
        ├─ Verify AU₄ ?= h(SK_V || UID_k || T₄)
        │  └─ Passes → U_k authenticated ✓
        │  └─ Fails → Terminate ✗
        └─ Session established with key SK_V = SK_U ✓
```

---

## 6. Session Key Derivation - Mathematical Proof Diagram

```
GOAL: Show SK_U = SK_V

UAV Computation (Step 4):
━━━━━━━━━━━━━━━━━━━━━━━━━
SK_U = h(UID_k || a₂·AV₁ || AR₄)

Substituting values:
  AV₁ = a₁·G        (from Vehicle Step 1)
  AR₄ = a₃·AV₁ = a₃·(a₁·G) = a₃·a₁·G

Result:
  SK_U = h(UID_k || a₂·(a₁·G) || a₃·a₁·G)
       = h(UID_k || a₂·a₁·G || a₃·a₁·G)   ... (*)


Vehicle Computation (Step 5):
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SK_V = h(UID_k || a₁·AU₁ || AR'₄)

Substituting values:
  AU₁ = a₂·G        (from UAV Step 2)
  AR₁ = a₃·G        (from RSU Step 3)
  AR'₄ = a₁·AR₁ = a₁·(a₃·G) = a₁·a₃·G

Result:
  SK_V = h(UID_k || a₁·(a₂·G) || a₁·a₃·G)
       = h(UID_k || a₁·a₂·G || a₁·a₃·G)   ... (**)


PROOF OF EQUALITY:
━━━━━━━━━━━━━━━━━
From (*) and (**):
  a₂·a₁·G = a₁·a₂·G  (commutativity of scalar multiplication)
  a₃·a₁·G = a₁·a₃·G  (commutativity of scalar multiplication)

Therefore:
  SK_U = SK_V  ✓  PROVEN

                              ┌─────────────────────────────┐
                              │  SHARED SESSION KEY DERIVED │
                              │  For AES-256 or similar     │
                              │  symmetric encryption       │
                              └─────────────────────────────┘
```

---

## 7. Cryptographic Operations Hierarchy

```
UMAPE Protocol Cryptographic Stack
══════════════════════════════════════════════════════════════

Layer 4: Session Key Agreement
  ├─ SK_U/V = h(UID_k || a₂·a₁·G || a₃·a₁·G)
  └─ Used for symmetric encryption of subsequent messages

Layer 3: Message Authentication & Verification
  ├─ Verification hashes: h(A'₂ || b || T₂), etc.
  ├─ Mutual authentication tokens: AU₄, AR₃, etc.
  └─ Message integrity protection

Layer 2: ECC Point Operations
  ├─ Scalar multiplication: a·G (most expensive)
  ├─ Point addition: P + Q (rarely used directly)
  └─ Provide elliptic curve hardness assumptions

Layer 1: Cryptographic Primitives
  ├─ ECDHP hardness (session key security)
  ├─ ECDLP hardness (identity protection)
  └─ Hash function one-wayness (credential hiding)

Layer 0: Mathematical Foundations
  ├─ Elliptic Curve: y² = x³ + mx + n (mod p)
  ├─ Finite Field: F_p
  └─ Group Theory
```

---

## 8. Attack Prevention Mechanisms

```
REPLAY ATTACK Prevention:
─────────────────────────
  Mechanism: Timestamp + Random number
  
  Attack Scenario:
    Adversary captures M₁ at time T₁
    Adversary replays M₁ at time T₁ + Δt
    
  Defense:
    UAV receives M₁ at T₁ + Δt
    Checks: |T₁ + Δt - T_now| ≤ ΔT_window (5 seconds)
    Result: Verification fails ✓
            Replay detected ✓
            Authentication rejected ✓


IMPERSONATION ATTACK Prevention:
────────────────────────────────
  To forge Vehicle authentication:
    Adversary must compute: AV₃* = AV₂·a₁ + c
    
  Problem: Adversary doesn't know a₁ (private)
  
  To obtain a₁:
    Given: AV₁ = a₁·G
    Solve: a₁ = log_G(AV₁)  [Discrete Log]
    Complexity: ECDLP (computationally infeasible)
    
  Result: Impersonation impossible ✓


MAN-IN-THE-MIDDLE ATTACK Prevention:
─────────────────────────────────────
  Attack: Adversary intercepts and modifies message
  
  Scenario: M₁ = {AV₁, AV₂, AV₃, T₁}
           M₁' = {AV₁', AV₂', AV₃', T₁}  [modified]
  
  Defense:
    UAV checks: AV₃*·G ?= AV₂*·AV₁* + A₃
    If M₁' was forged: Check will fail ✓
    Authentication rejected ✓
    
  Result: MIM attack prevented by verification ✓


SESSION KEY DISCLOSURE Prevention:
──────────────────────────────────
  Suppose adversary captures:
    - All messages: M₁, M₂, M₃, M₄
    - Knows: UID_k, A₁, A₂, A₃, etc.
    - Public values: AV₁, AU₁, AR₁, AR₄
  
  To compute SK:
    SK = h(UID_k || a₂·a₁·G || a₃·a₁·G)
    
  Problem: Needs a₁, a₂, or a₃
  
  Given: AV₁ = a₁·G, AU₁ = a₂·G, AR₁ = a₃·G
  Solve: a_i = log_G(point_i)
  Complexity: ECDLP (computationally infeasible)
  
  Result: Session key protected ✓
```

---

## 9. Performance Metric Visualization

```
COMPUTATION TIME COMPARISON
════════════════════════════════════════════════════════════

UMAPE:        ████░░░░░░░░░░░░░░░░░░░░  4.26 ms   ✓ Baseline
Wang[7]:      ████████░░░░░░░░░░░░░░░░░░  5.70 ms   +33.6%
Bagga[3]:     ██████░░░░░░░░░░░░░░░░░░░░  5.22 ms   +22.3%
Wang[10]:     ██████░░░░░░░░░░░░░░░░░░░░  4.75 ms   +11.3%
Miao[6]:      ██████░░░░░░░░░░░░░░░░░░░░  4.95 ms   +13.3%
Xie[27]:      ██████████████░░░░░░░░░░░░░  8.52 ms   +98.0%
Meng[26]:     ██████████████░░░░░░░░░░░░░  8.52 ms   +97.9%

ENERGY CONSUMPTION COMPARISON
════════════════════════════════════════════════════════════

UMAPE:        ████░░░░░░░░░░░░░░░░░░░░  7.88 mJ   ✓ Baseline
Wang[10]:     ████░░░░░░░░░░░░░░░░░░░░░  7.81 mJ   -0.9%
Bagga[3]:     █████░░░░░░░░░░░░░░░░░░░░  8.58 mJ   +8.9%
Wang[7]:      ███████░░░░░░░░░░░░░░░░░░░  10.66 mJ  +35.1%
Miao[6]:      ████████░░░░░░░░░░░░░░░░░░  11.33 mJ  +43.5%
Xie[27]:      ███████████░░░░░░░░░░░░░░░░  13.39 mJ  +69.7%
Meng[26]:     ███████████░░░░░░░░░░░░░░░░  13.23 mJ  +67.8%

AVERAGE IMPROVEMENTS
════════════════════════════════════════════════════════════

Computation:  45.80% reduction compared to competitors
Energy:       45.05% reduction compared to competitors
Communication: Competitive at 3488 bits (436 bytes)
```

---

## 10. State Machine Diagram

```
                    ┌─────────────────┐
                    │  NOT_REGISTERED │
                    │   (Initial)     │
                    └────────┬────────┘
                             │ Registration
                             │ Request
                             ▼
              ┌──────────────────────────────┐
              │  REGISTRATION_IN_PROGRESS    │
              │  (TA verifying entity)       │
              └──────────┬─────────────────┬─┘
                         │                 │
                    Success               Failure
                         │                 │
                    ┌────▼──────┐    ┌────▼──────────┐
                    │ REGISTERED│    │ REG_FAILED    │
                    │ (Ready)   │    │ (Blacklist)   │
                    └─────┬─────┘    └───────────────┘
                          │
                    Auth Request
                          │
                    ┌─────▼─────────────────┐
                    │  AUTH_IN_PROGRESS     │
                    │  (5-step handshake)   │
                    └──────┬────────────┬───┘
                           │            │
                       Success      Timeout/Failure
                           │            │
                    ┌──────▼──┐  ┌──────▼─────────┐
                    │AUTHORIZED│  │AUTH_FAILED    │
                    │(Session  │  │(Reject conn)  │
                    │ Active)  │  └───────────────┘
                    └──────┬───┘
                           │
                   After Session TTL
                           │
                    ┌──────▼─────────────────┐
                    │  SESSION_EXPIRED       │
                    │  (New auth needed)     │
                    └───────────────────────┘
```

---

## 11. Data Flow Through 5 Steps

```
STEP 1 DATA FLOW:
─────────────────
Vehicle:    a₁ ──┐
            G  ──┼──► AV₁ = a₁·G ────────────────────────────┐
            A₄ ──┼──► AV₂ = h(A₄||UID_k||T₁) ────────────────┼─► M₁
            UID_k┤                                             │
            T₁  ─┤──► AV₃ = AV₂·a₁ + c ───────────────────────┘
                 │
                 └─► Send M₁ to UAV


STEP 2 DATA FLOW:
─────────────────
UAV:        AV₃ ──┐
            G  ──┼──► Verify: AV₃·G ?= AV₂·AV₁+A₃ ✓
            AV₁ ──┤
            AV₂ ──┤
                  │
            a₂ ──┐│
            G  ──┼┼──► AU₁ = a₂·G ─────────────────────────────┐
            UID_k┼┤                                             │
            b  ──┼┼──► AU₂ = UID_k ⊕ b ──────────────────────┼─► M₂
            A₂ ──┤│                                             │
            T₂  ─┤└──► AU₃ = h(A₂||b||T₂) ────────────────────┘
                 │
                 └─► Forward M₂ to RSU


STEP 3 DATA FLOW:
─────────────────
RSU:        AU₂ ──┐
            b  ──┼──► Recover: UID_k = AU₂ ⊕ b ✓
                 │
            UID_k┐
            A₁  ─┼──► Verify: AU₃ ?= h(A'₂||b||T₂) ✓ (A'₂ calculated)
            AU₃ ─┤
            b   ┐│
                 ││
            a₃ ──┼┼──► AR₁ = a₃·G ──────────────────────────────┐
            AU₁ ─┼┼──► AR₂ = a₃·AU₁ ──────────────────────────┐ │
            G  ──┼┼──► AR₃ = h(UID_k||AR₂||T₃) ────────────┼─┼─► M₃
            AV₁ ─┼┼──► AR₄ = a₃·AV₁ ──────────────────────┼─┘
            T₃  ─┤│                                        │
                 ││                                        └─► Send M₃
                 └┘


STEP 4 DATA FLOW:
─────────────────
UAV:        AR₁ ──┐
            a₂  ──┼──► Verify: AR₃ ?= h(UID_k||AR'₂||T₃) ✓
            T₃  ──┤      (AR'₂ = a₂·AR₁ calculated)
                  │
            UID_k ┐
            AV₁  ─┼──► SK_U = h(UID_k||a₂·AV₁||AR₄) ────────┐
            AR₄  ─┤      (a₂·AV₁ calculated)                 │
                  │                                           ├─► M₄
            SK_U ─┼──► AU₄ = h(SK_U||UID_k||T₄) ────────────┘
            T₄  ──┤
                  │
                  └─► Send M₄ to Vehicle


STEP 5 DATA FLOW:
─────────────────
Vehicle:    AR₁ ──┐
            a₁  ──┼──► Compute: AR'₄ = a₁·AR₁ ✓
            T₄  ──┤
                  │
            UID_k ┐
            AU₁  ─┼──► SK_V = h(UID_k||a₁·AU₁||AR'₄) ✓✓✓✓✓✓✓✓✓
            AR'₄ ─┤      (a₁·AU₁ calculated)
                  │
            SK_V ─┼──► Verify: AU₄ ?= h(SK_V||UID_k||T₄) ✓
            AU₄ ──┤
                  │
                  └─► SK_U = SK_V ✓ AUTHENTICATED
```

---

## 12. Security Property Coverage Matrix

```
                            Attack Vector / Security Property
Attack Type    │ Mechanism Used        │ Difficulty Level │ Status
───────────────┼──────────────────────┼──────────────────┼────────
Replay         │ Timestamp+Random      │ One-time token   │ ✓ SAFE
Impersonation  │ ECDLP hardness       │ 256-bit equiv    │ ✓ SAFE
MIM            │ Hash verification     │ Crypto. hard     │ ✓ SAFE
DoS            │ Validation overhead   │ Filtered traffic │ ✓ SAFE
De-sync        │ Stateless protocol    │ No sync needed   │ ✓ SAFE
Key Disclosure │ ECDHP hardness       │ 256-bit equiv    │ ✓ SAFE
Eavesdropping  │ Encrypted values      │ Crypto. hard     │ ✓ SAFE
Anonymity      │ Pseudonym usage       │ Per-session gen  │ ✓ SAFE
Traceability   │ Random numbers        │ Unlinkable       │ ✓ SAFE
Linkability    │ Different hashes      │ Per-auth unique  │ ✓ SAFE
Leakage        │ Hash one-wayness      │ Crypto. hard     │ ✓ SAFE

Overall Coverage: 11/11 properties ✓ 100% Complete
```

---

**Document Generated From**: UMAPE IEEE Paper (Ghosh, Das, Bagchi 2025)
**Last Updated**: Protocol Specification v1.0
**Status**: Complete Visual Documentation
