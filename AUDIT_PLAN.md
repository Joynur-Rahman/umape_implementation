# UMAPE Classical Baseline - Honest QA Audit Plan

**Purpose:** Establish whether the UMAPE implementation is production-ready for classical baseline verification  
**User Request:** "Do not mark as paper-verified until direct PDF comparison is complete"  
**Status:** Audit initiated 2024-12-04

---

## Situation

The repository contains conflicting claims about verification completeness:

| Document | Claim | Status |
|----------|-------|--------|
| `PAPER_EQUATION_MAPPING.txt` (historical) | 29/33 equations verified; 2 critical gaps (Steps 2a, 3a) | Detailed, includes missing equations |
| `EQUATION_VERIFICATION_FRAMEWORK.md` (recent) | "27/27 equations verified" | Framework created but NOT validated against PDF |
| Repository README | "95% complete, formal security proofs" | Overstated per user review |
| GitHub PR #11 | "Equation framework completed" | Merged but framework is unverified |
| `src/umape_corrected.py` Line 213-218 | Equation 4: `A4 = h(c \|\| VID \|\| password)` | CONTRADICTS framework? |

**Critical Issue:** We cannot certify baseline completeness while disagreeing on what the paper actually specifies.

---

## Audit Scope

### Phase 1: Paper-to-Implementation Mapping (This Week)
For each equation in the UMAPE paper:
1. **Extract** exact formula from PDF (page, section reference)
2. **Locate** corresponding code in implementation
3. **Compare** formula vs. code (noting parameter order, type conversions, edge cases)
4. **Verify** code path is executed in real protocol runs (not dead code)
5. **Identify** test coverage (unit tests that exercise this equation)
6. **Record** discrepancies with evidence

### Phase 2: Implementation Correctness (In Progress)
- M3 timestamp validation: ✅ **DONE** (5-second replay window)
- Step 5 unit tests: ✅ **DONE** (9 focused tests with real method calls)
- Tests call actual methods, not recompute verification: ✅ **DONE**

### Phase 3: Specification Correctness (BLOCKED)
- Vehicle authentication verification (Step 2a): ❌ **NOT IMPLEMENTED** (from historical mapping)
- UAV authentication verification (Step 3a): ❌ **NOT IMPLEMENTED** (from historical mapping)

---

## Specific Blockers

### Blocker 1: Equation 4 Parameter Order Mismatch
**Location:** `src/umape_corrected.py` lines 213-218

**Framework says:**
```
A4 = h(c || VID || password)
```

**Code implements:**
```python
A4 = self.crypto_hash.hash(
    c_bytes,
    vehicle_id_bytes,
    password_bytes
)
```

**Paper says:** ??? (Need to check PDF directly)

**What we need:**
1. Find Vehicle Registration section in original UMAPE paper
2. Record exact formula for A4
3. Confirm whether code matches or framework is wrong
4. If mismatch, determine which is security-correct

---

### Blocker 2: Step 2a Vehicle Authentication Equation Missing
**Step:** UAV receives M1 from Vehicle

**What paper specifies:**
- UAV must verify Vehicle is authentic
- Likely equation: `AV3 · G = AV2 · AV1 + A3`

**Current implementation:** Only timestamp check (line 383 in `umape_corrected.py`)

**What we need:**
1. Confirm this equation is in the paper
2. Verify which equation UAV uses to authenticate Vehicle
3. Confirm Vehicle's A3 credential is available to UAV
4. Implement cryptographic verification (not just timestamps)

---

### Blocker 3: Step 3a UAV Authentication Equation Missing
**Step:** RSU receives M2 from UAV

**What paper specifies:**
- RSU must verify UAV is authentic
- Likely equation: `AU3 = h(A2' || b || T2)` where `A2' = h(UID_k || A1 || b)`

**Current implementation:** Deferred (line 597 in `umape_corrected.py`)

**What we need:**
1. Confirm AU3 verification equation in paper
2. Verify RSU can recompute A2' from stored credentials
3. Implement AU3 verification with fatal failure (not just logging)

---

### Blocker 4: Step 5 Equation Audit
**Step:** Vehicle processes M4 response from UAV

**Current status:**
- 9 unit tests added (Step 5 test file)
- Tests call real `_uav_step4()` method
- Tests verify `SK_V` derivation and `AU4` confirmation

**What we need:**
1. Confirm all Step 5 equations are tested
2. Verify test coverage includes:
   - `AR'₄ = a1 · AR1` (line 925-928)
   - `SK_V = h(UID_k || a1 · AU1 || AR'₄)` (line 931-934)
   - `AU'₄ = h(SK_V || UID_k || T4)` (line 937-940)
   - `AU4 == AU'₄` verification (line 942-944)
3. Verify tests exercise rejection paths (AU4 mismatch, timestamp freshness)

---

## Action Items

### Critical (Before Baseline Verification)
- [ ] **Equation 4:** Read UMAPE paper Vehicle Registration section; confirm correct formula
- [ ] **Step 2a:** Read UMAPE paper Step 2a (UAV verification); identify authentication equation
- [ ] **Step 3a:** Read UMAPE paper Step 3a (RSU verification); identify AU3 verification equation
- [ ] **Step 5:** Read UMAPE paper Step 5; verify all 4 equations are tested

### High (Before PQC Extension)
- [ ] Create **Honest Audit Report** with:
  - Page references to paper for each equation
  - Side-by-side code snippets
  - Verification status (match/mismatch/missing)
  - Test coverage (which tests exercise each equation)
- [ ] Update README to remove "95% complete," "27/27 verified," "formal security proofs"
- [ ] Make timestamp window (5.0s hardcoded) configurable in code

### Medium (Documentation)
- [ ] Reconcile `PAPER_EQUATION_MAPPING.txt` and `EQUATION_VERIFICATION_FRAMEWORK.md`
- [ ] Document design ambiguities (Vehicle's access to AU1, UID_k in M4)
- [ ] Identify any equations missing from both mapping documents

---

## Success Criteria

**Baseline is verified when:**
1. All 27+ equations extracted from paper with page references
2. Each equation compared against implementation with evidence
3. All discrepancies documented (Equation 4 order, missing Steps 2a/3a, etc.)
4. Test coverage audited (what tests exercise each rejection path)
5. Missing equations identified and prioritized
6. README reflects honest completion status

**NOT verified if:**
- Framework says "27/27" without checking paper
- Equations checked against code, not paper
- Verification equations (Steps 2a, 3a) remain missing
- Hardcoded constants (5s timestamp window) unmarked as such

---

## References

- **Historical mapping:** `docs/PAPER_EQUATION_MAPPING.txt` (identifies 29/33 implemented, 2 missing, 2 partial)
- **Recent framework:** `EQUATION_VERIFICATION_FRAMEWORK.md` (claims 27/27 without PDF check)
- **Paper PDF:** `UMAPE_A_UAV-Assisted_Secure_Mutual_Authentication_Protocol_Using_Edge-Computing_for_Enhanced_IoV_Systems.pdf`
- **Implementation:** `src/umape_corrected.py` (lines 213-1080 protocol code)
- **Tests:** `tests/test_step5_vehicle_final.py` (9 Step 5 tests), `tests/test_phase2_fixes.py` (earlier fixes)

---

## User Guidance

From summarized context:
- "27/27 equations verified claim is premature"
- "Equation 4 formula mismatch; Step 5 not audited"
- "Direct PDF comparison needed"
- "Proper audit needs specification correctness, implementation correctness, execution correctness, test correctness"
- "Keep project in classical verification phase until PDF checked equation-by-equation"

This audit plan operationalizes those requirements.
