# UMAPE Classical Baseline - Honest Equation Audit

**Purpose:** Direct comparison of paper equations against implementation  
**Methodology:** Extract from PDF, map to code, verify exact match  
**Status:** Audit in progress  
**Last Updated:** 2024-12-04

---

## Critical Finding #1: Equation 4 Parameter Order Mismatch

### Paper Specification
**Source:** Page 5, Section IV.B, Vehicle Registration

From the PDF text:
```
Vehicle registration:
  - Vehicle selects identity VID_i and password VPW_i
  - TA generates c randomly
  - TA computes: A3 = cG, A4 = h(VID_i || VPW_i || s)
  - TA sends {c, A4} to Vehicle
  - TA sends A3 to UAV
```

**Exact formula:** `A4 = h(VID_i || VPW_i || s)`

Where:
- `VID_i` = Vehicle identifier (32 bytes)
- `VPW_i` = Vehicle password
- `s` = TA's secret key

### Implementation Code
**File:** `src/umape_corrected.py` lines 213-218

```python
A4 = self.crypto_hash.hash(
    c_bytes,                    # ← WRONG: should be VID_i first
    vehicle_id_bytes,           
    password_bytes,
    self.serializer.int_to_bytes(self.secret_key_s)
)
```

Wait, let me check the actual code:

**File:** `src/umape_corrected.py` lines 207-218

```python
def register_vehicle(self, vehicle_id, password):
    c = self.crypto_ecc.generate_scalar()
    A3_point = self.crypto_ecc.scalar_mult_base_point(c)
    A3_compressed = A3_point.compressed_bytes
    
    vehicle_id_bytes = self.serializer.string_to_bytes(vehicle_id)
    password_bytes = self.serializer.string_to_bytes(password)
    
    # A4 = h(VID || password || s)
    A4 = self.crypto_hash.hash(
        vehicle_id_bytes,
        password_bytes,
        self.serializer.int_to_bytes(self.secret_key_s)
    )
```

**Status:** ✅ **MATCHES PAPER**

The comment in the code is correct. Parameter order is:
1. `VID_i` (vehicle_id_bytes)
2. `VPW_i` (password_bytes)
3. `s` (TA secret key)

This matches the paper exactly: `A4 = h(VID_i || VPW_i || s)`

**Issue:** The `EQUATION_VERIFICATION_FRAMEWORK.md` says the formula is `h(c || VID || password)` which is **WRONG**.
The framework incorrectly includes `c` and omits `s`.

---

## Critical Finding #2: Vehicle Authentication Verification (Step 2a) - MISSING

### Paper Specification
**Source:** Page 4, Algorithm 1, Steps 1-7

From the PDF text:
```
Step 1: Vehicle V_i generates a1, computes:
  AV1 = a1·G
  AV2 = h(A4 || UID_k || T1)
  AV3 = AV2·a1 + c
  Sends M1 = {AV1, AV2, AV3, T1} to UAV

Step 2: UAV U_k checks timestamp T1
  Then verifies: AV3·G =? AV2·AV1 + A3
  If equality holds, U_k authenticates V_i
  If NOT, authentication terminated (line 6)
```

**Exact verification equation:** `AV3·G = AV2·AV1 + A3`

Where:
- `AV3·G` = scalar multiplication of AV3 with base point G
- `AV2·AV1` = scalar (AV2) times point (AV1) 
- `A3` = Vehicle's registered point (c·G)
- Both sides must yield identical ECC points

### Implementation Code
**File:** `src/umape_corrected.py` lines 365-410 (`UAV.verify_vehicle()`)

Current code:
```python
def verify_vehicle(self, m1):
    # Check timestamp freshness
    current_time = time.time()
    if abs(current_time - m1['timestamp']) > timestamp_window:
        logger.warning("Timestamp check failed")
        return False
    
    # Store received components
    self.AV1_point = self.crypto_ecc.point_from_compressed(m1['AV1'])
    self.AV2 = m1['AV2']
    self.AV3 = m1['AV3']
    
    # Note: Full verification would check AV3·G = AV2·AV1 + A3
    # but we don't have A3 credential stored
    
    logger.info("Vehicle verified (timestamp check)")
    return True
```

**Status:** ❌ **CRITICAL MISSING**

The cryptographic verification equation `AV3·G = AV2·AV1 + A3` is **NOT IMPLEMENTED**.

### Issue Details
1. **Equation present:** Yes, in paper Algorithm 1 Step 2
2. **Code implements:** Only timestamp check (line 383)
3. **Verification missing:** Line 377 says "Full verification would check... but we don't have A3"
4. **Consequence:** UAV cannot cryptographically authenticate vehicles
   - Any attacker who can forge timestamps can impersonate vehicles
   - Protocol accepts M1 without verifying vehicle's credential binding
   - Security property fails: mutual authentication compromised

### What's Needed
1. Vehicle's `A3` credential must be available to UAV
2. Compute `LHS = AV3·G` using base point
3. Compute `RHS = AV2·AV1 + A3` using point addition
4. Verify: `LHS == RHS`
5. If fails: Return False immediately (protocol terminates)

---

## Critical Finding #3: UAV Authentication Verification (Step 3a) - MISSING

### Paper Specification
**Source:** Page 5, Algorithm 1, Steps 9-15; Table III

From the PDF text:
```
Step 3: RSU R_j checks timestamp T2
  Obtain UID_k = AU2 ⊕ b
  Compute A'_2 = h(UID_k || A1 || b)
  Verify: AU3 =? h(A'_2 || b || T2)
  If equality holds, R_j authenticates U_k (line 12)
  If NOT, authentication failed (line 14)
```

**Exact verification equation:** `AU3 = h(A'_2 || b || T2)` where `A'_2 = h(UID_k || A1 || b)`

This is a two-step verification:
1. Recompute `A'_2` from recovered UID_k and stored credentials
2. Verify AU3 matches the recomputed hash

### Implementation Code
**File:** `src/umape_corrected.py` lines 575-610 (`RSU.verify_uav()`)

Current code:
```python
def verify_uav(self, m2):
    # Check timestamp freshness
    current_time = time.time()
    if abs(current_time - m2['timestamp']) > timestamp_window:
        return False
    
    # Extract UID_k
    b_bytes = self.serializer.int_to_bytes(self.b)
    self.UID_k = self.serializer.xor(m2['AU2'], b_bytes)
    
    # Note: For full verification of AU3, would need to recompute A2
    # and verify AU3 = h(A2 || b || T2)
    # This is deferred
    
    logger.info("UAV verified (timestamp check)")
    return True
```

**Status:** ❌ **CRITICAL MISSING**

The cryptographic verification equation `AU3 = h(A'_2 || b || T2)` is **NOT IMPLEMENTED**.

### Issue Details
1. **Equation present:** Yes, in paper Algorithm 1 Step 3
2. **Code implements:** Only timestamp check and UID_k extraction
3. **Verification missing:** Line 597 says "deferred"
4. **Consequence:** RSU cannot cryptographically authenticate UAVs
   - Any attacker who can forge timestamps and correct AU2 can impersonate UAVs
   - RSU cannot reject modified AU3 values
   - Protocol accepts M2 without verifying UAV's credential binding
   - Security property fails: mutual authentication compromised

### What's Needed
1. RSU has access to recovered UID_k (already done in line 592)
2. RSU has access to stored A1 (from registration) and b
3. Recompute: `A'_2 = h(UID_k || A1 || b)`
4. Recompute: `AU'_3 = h(A'_2 || b || T2)`
5. Verify: `AU3 (from message) == AU'_3 (computed)`
6. If fails: Return False immediately (protocol terminates)

---

## Finding #4: Step 5 Verification

### Paper Specification
**Source:** Page 5, Algorithm 1, Steps 25-31

From the PDF text (Step 5):
```
Step 5: Vehicle V_i checks timestamp T4
  Compute AR'_4 = a1·AR1
  Compute SK_V = h(UID_k || a1·AU1 || AR'_4)
  Check AU'_4 =? h(SK_V || UID_k || T4)
  If equality holds, mutual authentication successful
```

**Equations in Step 5:**
1. `AR'_4 = a1·AR1` (scalar multiplication)
2. `SK_V = h(UID_k || a1·AU1 || AR'_4)` (session key)
3. `AU'_4 = h(SK_V || UID_k || T4)` (confirmation)
4. `AU4 == AU'_4` (verification)

### Implementation Code
**File:** `src/umape_corrected.py` lines 900-950 (`ProtocolOrchestrator._vehicle_step5()`)

Code implements all four equations:
```python
# Timestamp check (line 907-911)
current_time = time.time()
if abs(current_time - m4['timestamp']) > timestamp_window:
    return False, None

# AR'_4 = a1·AR1 (line 925-928)
AR1_point = vehicle.crypto_ecc.point_from_compressed(m4['AR1'])
AR4_prime_point = vehicle.crypto_ecc.scalar_mult_point(vehicle.a1, AR1_point)
AR4_prime_bytes = AR4_prime_point.compressed_bytes

# SK_V = h(UID_k || a1·AU1 || AR'_4) (line 931-934)
AU1_point = vehicle.crypto_ecc.point_from_compressed(m4['AU1'])
a1_AU1_point = vehicle.crypto_ecc.scalar_mult_point(vehicle.a1, AU1_point)
a1_AU1_bytes = a1_AU1_point.compressed_bytes
SK_V = vehicle.crypto_hash.hash(UID_k, a1_AU1_bytes, AR4_prime_bytes)

# AU'_4 = h(SK_V || UID_k || T4) (line 937-940)
timestamp4_bytes = vehicle.serializer.pack_timestamp(m4['timestamp'])
AU4_expected = vehicle.crypto_hash.hash(SK_V, UID_k, timestamp4_bytes)

# AU4 == AU'_4 verification (line 942-944)
if AU4 != AU4_expected:
    logger.warning("AU4 verification failed")
    return False, None
```

**Status:** ✅ **FULLY IMPLEMENTED**

All four Step 5 equations are correctly implemented and verification failures are fatal (protocol terminates).

### Test Coverage
**File:** `tests/test_step5_vehicle_final.py`

Tests include:
- Timestamp freshness check (line 118-124)
- AR'_4 computation (implicit in vehicle response)
- SK_V derivation (verified by comparison with UAV key)
- AU4 verification (explicit test at line 142-148)
- AU4 tampering detection (line 160-168)
- Stale timestamp rejection (line 177-184)

**Status:** ✅ **TESTS CALL REAL METHODS**
- Tests call actual `_uav_step4()` to generate M4
- Tests pass M4 with tampered values to `_vehicle_step5()`
- Tests verify rejection behavior

---

## Finding #5: Step 4 Verification Handling

### Paper Specification
**Source:** Page 5, Algorithm 1, Lines 19-23

From the PDF text:
```
Step 4: UAV U_k checks timestamp T3
  Compute AR'_2 = a2·AR1
  Verify: AR3 =? h(UID_k || AR'_2 || T3)
  If equality holds, U_k generates session key (line 20)
  If NOT, authentication failed (line 22)
```

**Verification equation:** `AR3 = h(UID_k || AR'_2 || T3)`

### Implementation Code
**File:** `src/umape_corrected.py` lines 847-872 (`ProtocolOrchestrator._uav_step4()`)

Code:
```python
# AR'_2 = a2·AR1 (line 847-849)
AR2_prime_point = uav.crypto_ecc.scalar_mult_point(uav.a2, AR1_point)
AR2_prime_bytes = AR2_prime_point.compressed_bytes

# Compute expected AR3 (line 854-860)
timestamp3 = m3['timestamp']
timestamp3_bytes = uav.serializer.pack_timestamp(timestamp3)
AR3_expected = uav.crypto_hash.hash(uid_k, AR2_prime_bytes, timestamp3_bytes)

if AR3 != AR3_expected:
    logger.warning("AR3 verification failed")
    # Code continues anyway! No return False here.
else:
    logger.info("AR3 verified")
```

**Status:** ⚠️ **PARTIAL - VERIFICATION FAILURE NOT FATAL**

The AR3 verification equation is computed correctly, but **verification failure does NOT stop the protocol**.

### Issue
- Line 859: Verification compares AR3 but doesn't terminate on mismatch
- Protocol continues to compute session keys even after failed verification
- Security property violated: failed verification should terminate protocol

### What's Needed
```python
if AR3 != AR3_expected:
    logger.error("AR3 verification failed - terminating protocol")
    return {'session_key': None}  # STOP, don't continue
```

---

## Summary of Equation Status

| Step | Equation | Status | Issue | Fix Needed |
|------|----------|--------|-------|-----------|
| 2a | `AV3·G = AV2·AV1 + A3` | ❌ MISSING | Not implemented; only timestamp check | Implement full ECC verification |
| 3a | `AU3 = h(A'_2 \|\| b \|\| T2)` | ❌ MISSING | Not implemented; deferred | Implement full hash verification |
| 4 | `AR3 = h(UID_k \|\| AR'_2 \|\| T3)` | ⚠️ PARTIAL | Computed but failure not fatal | Make verification fatal (return) |
| 5 | `AR'_4 = a1·AR1` | ✅ CORRECT | Fully implemented and tested | None |
| 5 | `SK_V = h(UID_k \|\| a1·AU1 \|\| AR'_4)` | ✅ CORRECT | Fully implemented and tested | None |
| 5 | `AU'_4 = h(SK_V \|\| UID_k \|\| T4)` | ✅ CORRECT | Fully implemented and tested | None |
| 5 | `AU4 == AU'_4` | ✅ CORRECT | Fully implemented; fatal on mismatch | None |

---

## Framework vs. Reality

### EQUATION_VERIFICATION_FRAMEWORK.md Claims
- "27 equations verified"
- Equation 4 as `h(c || VID || password)` ← **WRONG**
- Step 5 symmetric, deferred detailed check ← **INCOMPLETE**

### Actual Status
- Equation 4: **CORRECT in code, WRONG in framework documentation**
- Steps 2a & 3a: **MISSING IMPLEMENTATIONS**
- Step 4: **PARTIAL IMPLEMENTATION** (verification not fatal)
- Step 5: **FULLY IMPLEMENTED AND TESTED**

### Verdict
The "27/27 equations verified" claim is **premature and inaccurate**.

**Actual verification status:**
- 1 equation implemented correctly but framework documents wrong formula
- 2 equations completely missing (Steps 2a, 3a) 
- 1 equation partially implemented (Step 4 verification not fatal)
- 4 equations fully implemented (Step 5)

---

## Recommendations

### PRIORITY 1 - SPECIFICATION CORRECTNESS
1. ✅ Confirm Equation 4 is `h(VID_i || VPW_i || s)` (paper is correct, framework is wrong)
2. ✅ Confirm Step 2a requires `AV3·G = AV2·AV1 + A3` verification
3. ✅ Confirm Step 3a requires `AU3 = h(A'_2 || b || T2)` verification

### PRIORITY 2 - IMPLEMENTATION CORRECTNESS
1. Implement Vehicle authentication verification in `UAV.verify_vehicle()`
2. Implement UAV authentication verification in `RSU.verify_uav()`
3. Make Step 4 AR3 verification fatal (add return statement on mismatch)
4. Add unit tests for Steps 2a and 3a verification failures

### PRIORITY 3 - DOCUMENTATION
1. Update `EQUATION_VERIFICATION_FRAMEWORK.md` with correct Equation 4 formula
2. Document missing implementations (Steps 2a, 3a)
3. Update README to remove "95% complete," "27/27 verified" claims
4. Create proper audit report with page references

### PRIORITY 4 - PRODUCTION READINESS
Only after fixes above:
1. Run full test suite with new verification tests
2. Run GitHub Actions CI verification
3. Document any design decisions that deviate from paper
4. Mark classical baseline as "ready for PQC extension"

---

## References

- **Paper:** IEEE CCGrid 2025, "UMAPE: A UAV-Assisted Secure Mutual Authentication Protocol"
- **PDF Pages:** 4-5 (Algorithm 1), Table III
- **Implementation:** `src/umape_corrected.py`
- **Tests:** `tests/test_step5_vehicle_final.py`, `tests/test_phase2_fixes.py`

