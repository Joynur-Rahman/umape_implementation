# Independent Audit Findings - Paper Fidelity Review

**Date:** 2024-12-04  
**Reviewer:** Independent verification against IEEE CCGrid 2025 paper  
**Verdict:** Research prototype, not production-ready or paper-faithful

---

## Executive Summary

The UMAPE implementation contains most core equations but has three critical protocol-compatibility issues and significant test coverage gaps. Claims of "all 27 equations verified" and "production ready" are not justified.

---

## 1. Paper-to-Code Verification Matrix

| Protocol Stage | Paper Requirement | Current Code | Verdict |
|---|---|---|---|
| Setup | S = s·G | TrustedAuthority.setup_phase() | ✅ Match |
| RSU Registration | A₁ = h(s\|RID_j\|a) | register_rsu() | ✅ Match |
| UAV Registration | A₂ = h(UID_k\|A₁\|b) | register_uav() | ✅ Match |
| Vehicle Registration | A₃ = c·G, A₄ = h(VID_i\|VPW_i\|s) | register_vehicle() | ✅ Match |
| Step 1 | AV₁ = a₁·G, AV₂ = h(A₄\|UID_k\|T₁), AV₃ = AV₂·a₁ + c | Vehicle.initiate_authentication() | ⚠️ Partial |
| Step 2a | Verify: AV₃·G = AV₂·AV₁ + A₃ | UAV.verify_vehicle() | ✅ Present |
| Step 2b | AU₁ = a₂·G, AU₂ = UID_k ⊕ b, AU₃ = h(A₂\|b\|T₂) | UAV.forward_to_rsu() | ✅ Match |
| Step 3a | Recover UID_k, verify AU₃ = h(A'₂\|b\|T₂) | RSU.verify_uav() | ✅ Equivalent |
| Step 3b | AR₁ = a₃·G, AR₂ = a₃·AU₁, AR₃ = h(UID_k\|AR₂\|T₃), AR₄ = a₃·AV₁ | RSU.forward_to_uav() | ✅ Match |
| Step 4 | Verify AR3, derive SK_U, calculate AU4 | ProtocolOrchestrator._uav_step4() | ✅ Match |
| Step 5 | Derive AR'₄, SK_V, verify AU4 | ProtocolOrchestrator._vehicle_step5() | ✅ Match |

**Key limitation:** Equations matching the paper does not prove the distributed protocol is correctly implemented.

---

## 2. Critical Protocol-Compatibility Issues

### Issue 1: Vehicle Credential Distribution Not Paper-Compliant (CRITICAL)

**Paper specification (Section IV, page 5):**
> "TA sends {A₃} to UAV for future computation"

**Current code (src/umape_corrected.py):**
```python
uav.verify_vehicle(
    m1,
    vehicle_A3_point=vehicle.A3_point,  # ← Direct orchestrator pass
    timestamp_window=timestamp_window
)
```

**Problem:**
- UAV should maintain persistent storage of registered vehicle credentials
- Orchestrator should NOT pass `vehicle.A3_point` directly from Vehicle object
- This violates the TA-mediated registration model in the paper

**Required fix:**
1. Add `registered_vehicles` dict to UAV (maps vehicle_id → A3_point)
2. Add method: `UAV.register_vehicle_credential(vehicle_id, A3_point)`
3. Call this during TA registration for each vehicle
4. Update `verify_vehicle()` to look up A3 from internal store by vehicle_id
5. Remove `vehicle_A3_point` parameter from `verify_vehicle()` signature

---

### Issue 2: Identity Encoding Inconsistency (HIGH)

**Problem location 1 - TA registration (src/umape_corrected.py):**
```python
uav_id_bytes = uav_id_bytes.ljust(32, b'\x00')  # Pads to 32 bytes
```

**Problem location 2 - Step 1 (Vehicle.initiate_authentication()):**
```python
uav_id_bytes = uav_id.encode('utf-8')  # Raw UTF-8, NO padding
self.AV2 = self.crypto_hash.hash(
    self.A4, uav_id_bytes, timestamp_bytes
)
```

**Paper specification:**
- Uses UID_k consistently throughout
- No specification of how UID_k is encoded

**Problem:**
- TA registration pads UID_k to 32 bytes
- Vehicle Step 1 uses raw UTF-8 encoding
- This causes hash mismatches if UID_k appears in authentication checks

**Required fix:**
1. Choose one canonical encoding for UID_k (recommend 32-byte padded)
2. Apply consistently in:
   - TA.register_uav()
   - Vehicle.initiate_authentication() - when hashing UID_k
   - All other protocol steps
3. Add test verifying UID_k encoding is consistent

---

### Issue 3: M4 Message Format Not Paper-Compliant (HIGH)

**Paper specification (Section IV, page 5):**
```
M₄ = {AR₁, AU₁, AU₄, T₄}
```

**Current code (ProtocolOrchestrator._uav_step4()):**
```python
m4 = {
    'AR1': m3['AR1'],
    'AR3': AR3,                    # ← NOT in paper M4
    'AR4': AR4_bytes,              # ← NOT in paper M4
    'AU4': AU4,
    'UID_k': uid_k,                # ← NOT in paper M4 (internal detail)
    'AU1': m2['AU1'],
    'timestamp': timestamp,
    'session_key': SK_U,           # ← NOT transmitted (internal diagnostic)
}
```

**Problems:**
1. AR3 and AR4 are not part of M4 transmission (they're Step 3b outputs to UAV)
2. UID_k should not be transmitted (Vehicle already knows it from Step 1)
3. session_key is internal protocol state, not a transmitted field

**Required fix:**
1. Create two separate structures:
   - `m4_transmitted` = {AR1, AU1, AU4, T4} (what goes over the wire)
   - `step4_state` = {session_key, AR3, AR4, ...} (internal diagnostics)
2. Update `_vehicle_step5()` to accept only the transmitted M4 format
3. Add test asserting M4 contains exactly the four paper-specified fields
4. Vehicle must track UID_k from its own protocol state, not M4

---

## 3. Test Coverage Gaps

### Missing Negative Tests

| Test Area | What Tests Exist | Missing |
|---|---|---|
| Step 2a | Valid message, modified AV1/AV3 | **No test of TA-to-UAV credential provisioning** |
| Step 3a | Valid M2, modified AU2/AU3 | **No independent registration-distribution test** |
| Step 4 | Valid AR3, invalid AR3 | ✅ Adequate |
| M3 replay | Stale timestamp rejection | ⚠️ Needs dedicated configurable-window test |
| Step 5 | Valid M4, session key match | **No test of AU4 tampering rejection** |
| Step 5 replay | Not adequately demonstrated | **No dedicated stale-M4 timestamp test** |
| M4 format | Key size only | **No assertion that fields match paper spec** |

### Specific Test Deficiency

**Test:** `test_ar1_tampering_detected_in_ar3_verification`
- Tampers with AR1 at **Step 4** ✓
- Does NOT test AU4 tampering at **Step 5** ✗
- QA report incorrectly associates this with Step 5 confirmation

**Required new tests:**
1. AU4 tampering in Step 5 (should reject)
2. Stale M4 timestamp in Step 5 (should reject)
3. Missing AU1 field in M4 (should reject)
4. M4 with extra fields (should reject or ignore)
5. Configurable timestamp window boundary conditions

---

## 4. Cryptographic Implementation Concerns

### Established Issues

1. **Custom ECC arithmetic without constant-time guarantee**
   - `crypto_ecc.py` implements affine-coordinate scalar mult and point add
   - Uses scalar-dependent branches and modular inversions
   - Has NOT demonstrated constant-time execution

2. **Random scalar generation via modulo reduction**
   ```python
   self.secret_key = int.from_bytes(os.urandom(32), 'big') % self.order
   ```
   - Should use rejection sampling, not modulo
   - Introduces bias (small bias but non-zero)

3. **Ephemeral scalars not securely erased**
   - Stored in Python object attributes
   - No demonstrated key-erasure mechanism
   - Remain accessible until garbage collection

4. **No side-channel defense analysis**
   - Timing attacks: not analyzed
   - Cache attacks: not addressed
   - Fault injection: not considered

### Not Established by Tests

- Forward secrecy (session keys remain secure even if long-term keys compromised)
- Resistance to key compromise (once a key is leaked, what breaks?)
- Resistance to active network attacks (MITM, message injection, replay beyond timestamp)

**Consequence:** Cannot claim production-readiness or formal security without addressing these.

---

## 5. Equation Counting is Internally Inconsistent

**Problem:** QA documents claim "27/27 equations verified" but:

1. Numbered equations 1-27 omit the two verification predicates:
   - Step 2a: "AV₃·G = AV₂·AV₁ + A₃"  (verification, not computation)
   - Step 3a: "AU₃ = h(A'₂ || b || T₂)"  (verification predicate)

2. Category subtotals don't consistently add to 27:
   - Setup + Reg = 5
   - Step 1 = 4
   - Step 2a = 1 (skipped in some counts)
   - Step 2b = 3
   - Step 3a = 1 (skipped in some counts)
   - Step 3b = 5
   - Step 4 = 4 (depends on counting AR3 as separate)
   - Step 5 = 5 (depends on counting AU4 verification)
   - **Total variance: 25-28 depending on interpretation**

**Required:**
- Define precisely what counts as an equation
- Distinguish computation formulas from verification predicates
- Map each item to paper page, code location, and test
- Use consistent terminology

---

## 6. Final Verdict

| Criterion | Verdict | Evidence |
|---|---|---|
| **Protocol computation** | Mostly present | Table in Section 1 |
| **Authentication checks** | Implemented | verify_vehicle(), verify_uav() present |
| **Distributed credential handling** | Incomplete | Orchestrator passes A3 directly |
| **Exact message compatibility** | Deviations found | M4 has 7 fields instead of 4 |
| **Negative test coverage** | Incomplete | Missing AU4 tampering, M4 replay tests |
| **Side-channel protection** | Not established | Custom ECC, no constant-time proof |
| **Production readiness** | ✗ Not justified | Multiple issues above |
| **Paper fidelity** | ⚠️ Research prototype | Deviations in credential distribution and message format |

**Overall:** Suitable as a research prototype for understanding protocol structure. **Not suitable for production or as a certified reference implementation.**

---

## 7. Recommended Fix Priority

### Phase 1 (Critical Protocol Issues)
1. **Add UAV vehicle credential store** (Fix credential distribution)
   - Add `UAV.registered_vehicles` dict
   - Add `UAV.register_vehicle_credential()` method
   - Update TA to call registration for each vehicle-UAV pair
   - Update `verify_vehicle()` to look up A3 from store
   
2. **Standardize UID_k encoding** (Fix identity consistency)
   - Choose canonical encoding (recommend 32-byte padded)
   - Apply consistently across all protocol stages
   - Add test for encoding consistency

3. **Fix M4 message format** (Fix paper fidelity)
   - Separate transmitted message from internal state
   - M4 transmitted = {AR1, AU1, AU4, T4} only
   - Keep session_key separate from transmission
   - Add test asserting exact field set

### Phase 2 (Test Coverage)
4. Add AU4 tampering test (Step 5)
5. Add stale M4 timestamp test (Step 5)
6. Add M4 format validation test
7. Add configurable timestamp window tests

### Phase 3 (Cryptographic Concerns)
8. Document constant-time considerations or switch to constant-time library
9. Document forward secrecy analysis
10. Document key compromise impact analysis

### Phase 4 (Documentation)
11. Update README to remove "production ready" claim
12. Update equation count with precise definitions
13. Clarify prototype status and limitations

---

## Verification Limitation

This audit inspected the GitHub main source and test files but could not independently execute the test suite in this environment. GitHub also returned no push workflow runs or combined status checks for recent commits. Therefore, the documented test output is not independently reproduced by this audit.

---

## Next Steps

The most useful next action is to fix the three protocol-compatibility issues first (Phase 1). I can then audit the revised code against the paper again.

Fixing these issues would make the implementation suitable for:
- Publication as reference prototype
- Academic research on PQC extension
- Educational demonstrations of the protocol

It would NOT yet be suitable for:
- Production deployment without cryptographic hardening
- Security-critical systems
- Claims of formal verification

