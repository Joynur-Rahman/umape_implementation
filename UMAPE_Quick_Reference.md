# UMAPE Protocol - Quick Reference Guide

## Protocol Summary

**UMAPE** = UAV-Assisted Secure Mutual Authentication Protocol using Edge-Computing

**Purpose**: Lightweight, secure authentication for IoV systems using UAVs as relays and RSUs as edge nodes

---

## The 5 Authentication Steps (Core Protocol)

### Step 1: Vehicle → UAV (Initial Request)
```
Vehicle generates: a₁ ∈ F*ₚ
Computes:
  - AV₁ = a₁·G
  - AV₂ = h(A₄ || UID_k || T₁)
  - AV₃ = AV₂·a₁ + c

Sends: M₁ = {AV₁, AV₂, AV₃, T₁}
```

### Step 2: UAV Verification & UAV → RSU
```
UAV checks: AV₃·G ?= AV₂·AV₁ + A₃  ✓ Vehicle authenticated
UAV generates: a₂ ∈ F*ₚ
Computes:
  - AU₁ = a₂·G
  - AU₂ = UID_k ⊕ b
  - AU₃ = h(A₂ || b || T₂)

Sends: M₂ = {AV₁, AU₁, AU₂, AU₃, T₂}
```

### Step 3: RSU Verification & RSU → UAV
```
RSU checks: AU₃ ?= h(A'₂ || b || T₂)  ✓ UAV authenticated
RSU generates: a₃ ∈ F*ₚ
Computes:
  - AR₁ = a₃·G
  - AR₂ = a₃·AU₁
  - AR₃ = h(UID_k || AR₂ || T₃)
  - AR₄ = a₃·AV₁

Sends: M₃ = {AR₁, AR₃, AR₄, T₃}
```

### Step 4: UAV Verification & UAV → Vehicle
```
UAV checks: AR₃ ?= h(UID_k || AR'₂ || T₃)  ✓ RSU authenticated
UAV generates session key:
  SK_U = h(UID_k || a₂·AV₁ || AR₄)
Computes:
  - AU₄ = h(SK_U || UID_k || T₄)

Sends: M₄ = {AR₁, AU₁, AU₄, T₄}
```

### Step 5: Vehicle Verification & Session Key Agreement
```
Vehicle checks: AU₄ ?= h(SK_V || UID_k || T₄)  ✓ UAV authenticated
Vehicle generates same session key:
  SK_V = h(UID_k || a₁·AU₁ || AR'₄)

Result: SK_U = SK_V ✓ Mutual authentication complete!
```

---

## Registration Phase (3 Sub-phases)

### RSU Registration
```
RSU selects: RID_j
TA generates: random a
TA computes: A₁ = h(s || RID_j || a)
RSU stores: {A₁, b}
```

### UAV Registration
```
UAV selects: UID_k
TA generates: random b
TA computes: A₂ = h(UID_k || A₁ || b)
UAV stores: {A₂, A₃, b}
RSU receives: b (from TA)
```

### Vehicle Registration
```
Vehicle selects: VID_i, VPW_i
TA generates: random c
TA computes:
  - A₃ = c·G
  - A₄ = h(VID_i || VPW_i || s)
Vehicle stores: {c, A₄}
UAV receives: A₃ (from TA)
```

---

## Cryptographic Primitives Used

| Primitive | Function | Implementation |
|-----------|----------|-----------------|
| **ECC Scalar Multiplication** | Point multiplication: a·P | NIST P-256 |
| **ECC Point Addition** | Point addition: P + Q | Standard ECDS |
| **Hash Function** | h(x): one-way hash | SHA-256 |
| **XOR Operation** | Bitwise XOR: a ⊕ b | Standard XOR |
| **Concatenation** | Join values: a \|\| b | Binary concatenation |

---

## Security Properties Checklist

| Property | Status | Mechanism |
|----------|--------|-----------|
| Mutual Authentication | ✓ | Verification at each step |
| Anonymity | ✓ | No real identities transmitted |
| Untraceability | ✓ | Random values per session |
| Unlinkability | ✓ | Different hashes each session |
| Replay Attack Resistance | ✓ | Timestamps + random numbers |
| Impersonation Resistance | ✓ | ECDLP hardness |
| MIM Attack Resistance | ✓ | Hash verification |
| DoS Resistance | ✓ | Timestamp/hash validation |
| De-sync Resistance | ✓ | No state modification |
| Session Key Disclosure Resistance | ✓ | ECDHP hardness |
| Forward Secrecy | ✓ | Ephemeral random values |
| Short-term Secret Leakage Resistance | ✓ | Hash one-wayness |

---

## Performance Metrics

### Computation (Time)
```
Total: 9·T_ecm + 1·T_eca + 10·T_h = 4.26 ms
Breakdown by entity:
  - Vehicle:   1 T_ecm + 2 T_h = 0.474 ms
  - UAV:       2 T_ecm + 1 T_eca + 4 T_h = 0.952 ms
  - RSU:       1 T_ecm + 1 T_eca + 2 T_h = 0.476 ms

Improvement: 45.80% less than state-of-the-art
```

### Communication (Bits)
```
M₁: 320 + 160 + 160 + 32 = 832 bits
M₂: 320 + 320 + 160 + 160 + 32 = 992 bits
M₃: 320 + 160 + 320 + 32 = 832 bits
M₄: 320 + 320 + 160 + 32 = 832 bits
─────────────────────────────────────
Total: 3488 bits (436 bytes)
```

### Storage (Bits)
```
Vehicle:  320 bits (A₄ + c)
UAV:      640 bits (A₂ + A₃ + b + UID_k)
RSU:      320 bits (A₁ + b)
─────────────────────────
Total:    1440 bits (180 bytes)
```

### Energy (mJ)
```
Computation: 5.5712 mJ
Communication: 2.3108 mJ
─────────────────────
Total: 7.882 mJ

Improvement: 45.05% less than state-of-the-art
```

---

## Mathematical Hardness Assumptions

### ECDLP (Elliptic Curve Discrete Logarithm Problem)
**Given**: Points P and Q where Q = t·P
**Find**: Scalar t
**Difficulty**: Computationally infeasible (256-bit equivalent ~128-bit symmetric security)

### ECDHP (Elliptic Curve Diffie-Hellman Problem)
**Given**: Points P, t·P, u·P
**Compute**: t·u·P
**Difficulty**: Computationally infeasible (basis of session key security)

---

## Formal Verification Methods

### 1. Random Oracle (RO) Model
- Proves semantic security of session key
- Bound: APr(Y) ≤ Q²_h/(2^(l-1)) + (Q_s+Q_e)²/(2q) + 2(A_ECC(t) + max{...})
- Result: ✓ PASSED

### 2. Scyther Tool Verification
- Automated formal verification
- Unbounded session analysis
- Result: ✓ PASSED - All properties verified

### 3. Heuristic Security Analysis
- 11 security properties manually verified
- Result: ✓ PASSED - All properties satisfied

---

## Attack Resistance Summary

### Covered Attacks
✓ Replay Attacks - Timestamps + random numbers
✓ Impersonation Attacks - ECDLP hardness
✓ Man-in-the-Middle - Hash verification
✓ Denial of Service - Validation overhead
✓ De-synchronization - Stateless protocol
✓ Session Key Disclosure - ECDHP hardness
✓ Eavesdropping - Encrypted values
✓ Data Tampering - Hash verification
✓ Anonymity Breach - Pseudonym usage
✓ Traceability - Random values per session
✓ Message Linkability - Different hashes

---

## Implementation Checklist

- [ ] Choose NIST P-256 elliptic curve
- [ ] Implement ECC operations (multiplication, addition)
- [ ] Integrate SHA-256 hash function
- [ ] Implement XOR operations
- [ ] Generate random numbers cryptographically
- [ ] Implement 5-step authentication protocol
- [ ] Add timestamp validation (±5 second window)
- [ ] Test with various message sizes
- [ ] Verify session key agreement
- [ ] Test replay attack prevention
- [ ] Measure performance metrics
- [ ] Deploy with proper key management

---

## Key Generation & Storage

### Registration Phase Setup
```
TA Setup:
  - Select s ∈ F*_p (TA secret key)
  - Compute S = s·G (TA public key)
  - Publish parm = {p, Gr, G, S, h(·)}

Vehicle Registration:
  - Vehicle sends: VID_i, VPW_i
  - TA computes: A₃ = c·G, A₄ = h(VID_i || VPW_i || s)
  - Vehicle stores: {c, A₄}

UAV Registration:
  - UAV sends: UID_k
  - TA computes: A₂ = h(UID_k || A₁ || b)
  - UAV stores: {A₂, A₃, b}

RSU Registration:
  - RSU sends: RID_j
  - TA computes: A₁ = h(s || RID_j || a)
  - RSU stores: {A₁, b}
```

---

## Session Key Derivation Formula

Both parties independently compute:

**Vehicle Computation**:
```
SK_V = h(UID_k || a₁·AU₁ || AR'₄)
where:
  AU₁ = a₂·G (from UAV)
  AR'₄ = a₁·AR₁ = a₁·(a₃·G) = a₁·a₃·G
```

**UAV Computation**:
```
SK_U = h(UID_k || a₂·AV₁ || AR₄)
where:
  AV₁ = a₁·G (from Vehicle)
  AR₄ = a₃·AV₁ = a₃·(a₁·G) = a₃·a₁·G
```

**Result**: SK_U = SK_V (mathematical identity: a₁·a₂·G = a₂·a₁·G)

---

## Common Mistakes to Avoid

❌ **Don't**: Use weak RNG for a_i values
✓ **Do**: Use cryptographically secure RNG (os.urandom, SecureRandom, etc.)

❌ **Don't**: Skip timestamp validation
✓ **Do**: Check timestamp within ±5 second window

❌ **Don't**: Transmit real identities
✓ **Do**: Use temporary pseudonyms (hash-derived values)

❌ **Don't**: Use different hash functions
✓ **Do**: Consistently use SHA-256

❌ **Don't**: Reuse ephemeral random values (a_i)
✓ **Do**: Generate new random values per authentication

❌ **Don't**: Compress ECC points incorrectly
✓ **Do**: Use ANSI X9.62 standard encoding

❌ **Don't**: Transmit session key unencrypted
✓ **Do**: Use derived session key for subsequent communication encryption

---

## Quick Implementation Guide

### 1. Setup Phase (Once at system initialization)
```
Initialize elliptic curve parameters
Generate TA secret key s
Publish TA public key S = s·G
```

### 2. Registration Phase (Once per entity)
```
Receive identity from entity
Generate random values (a, b, c)
Compute authentication credentials
Return credentials to entity
```

### 3. Authentication Phase (Per session)
```
Step 1: Vehicle generates a₁, sends authentication request
Step 2: UAV verifies vehicle, generates a₂, forwards to RSU
Step 3: RSU verifies UAV, generates a₃, sends verification back
Step 4: UAV verifies RSU, generates session key, sends to vehicle
Step 5: Vehicle verifies UAV, generates same session key
```

### 4. Session Phase (Post-authentication)
```
Use SK_U/V for symmetric encryption of subsequent messages
Encrypt: C = Enc(SK, M)
Decrypt: M = Dec(SK, C)
```

---

## References & Further Reading

- **ECC Theory**: Koblitz (1987) - "Elliptic Curve Cryptosystems"
- **RO Model**: Bellare & Rogaway (1993) - "Random Oracles are Practical"
- **Scyther Tool**: Cremers (2008) - "The Scyther Tool"
- **IoV Security**: Original UMAPE paper (Ghosh, Das, Bagchi 2025)

---

**Document Generated**: From UMAPE IEEE Paper (CCGrid 2025)
**Last Updated**: 2025
**Status**: Complete Protocol Specification
