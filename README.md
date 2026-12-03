# UMAPE: UAV-Assisted Secure Mutual Authentication Protocol

A complete implementation of **UMAPE** - A UAV-Assisted Secure Mutual Authentication Protocol using Edge-Computing for Enhanced IoV Systems.

**Paper Authors:** Haradhan Ghosh, Debasis Das, Satya Bagchi  
**Implementation:** Python 3.8+  
**Reference:** Published at IEEE 25th International Symposium on Cluster, Cloud and Internet Computing (CCGrid) 2025

## Overview

UMAPE is a lightweight, secure, and efficient authentication protocol designed for Internet of Vehicles (IoV) systems enhanced with Unmanned Aerial Vehicles (UAVs). The protocol leverages:

- **Elliptic Curve Cryptography (ECC)** - NIST P-256
- **SHA-256 Hash Functions**
- **Edge Computing** - RSUs as edge nodes
- **Mutual Authentication** - All entities verify each other
- **Session Key Agreement** - Secure key derivation

### Key Features

✓ **Lightweight** - 45.80% computation reduction vs. SOTA  
✓ **Energy Efficient** - 45.05% energy reduction vs. SOTA  
✓ **Formally Verified** - Random Oracle (RO) model proof  
✓ **Secure** - 11 security properties verified  
✓ **Scalable** - Supports dynamic IoV environments  

## Project Structure

```
umape_implementaton/
├── umape_core.py              # Core protocol implementation
├── umape_protocol.py          # Protocol execution orchestration
├── security_analysis.py       # Security verification (11 properties + RO model)
├── performance_evaluation.py  # Performance metrics & benchmarks
├── test_umape.py             # Comprehensive test suite
├── README.md                 # This file
├── PROTOCOL_DETAILS.md       # Detailed protocol specification
└── requirements.txt          # Python dependencies
```

## Installation

```bash
# Clone or download the repository
cd umape_implementaton

# Install dependencies
pip install -r requirements.txt

# Run tests
python test_umape.py
```

## Quick Start

### 1. Basic Protocol Execution

```python
from umape_core import TrustedAuthority, Vehicle, UAV, RSU
from umape_protocol import ProtocolOrchestrator

# Initialize Trusted Authority
ta = TrustedAuthority()
ta.setup_phase()

# Register entities
ta.register_rsu("RSU_001")
uav_data = ta.register_uav("UAV_001", "RSU_001")
vehicle_data = ta.register_vehicle("VEH_001", "password123")

# Create entity instances
# (See test_umape.py for complete example)

# Execute protocol
orchestrator = ProtocolOrchestrator()
result = orchestrator.execute_protocol(vehicle, uav, rsu)

print(f"Authentication: {result['success']}")
print(f"Session Key: {result['session_key']}")
```

### 2. Security Analysis

```python
from security_analysis import SecurityPropertyVerifier, RandomOracleModel

# Verify security properties
verifier = SecurityPropertyVerifier()
properties = verifier.verify_all_properties()

# Formal security proof (Random Oracle Model)
ro_model = RandomOracleModel()
theorem_51 = ro_model.theorem_5_1(
    q_h=2**32,      # Hash queries
    q_s=2**20,      # Send queries
    q_e=2**20,      # Execute queries
    l=256,          # Hash output length (bits)
    q=2**32,        # Total queries
    a_ecc=1e-30,    # ECDLP success probability
    d_size=2**32,   # Password dictionary
    c_prime=1.0,    # Zipf parameter
    s_prime=0.0,    # Zipf parameter
)

print(f"Semantic Security: {theorem_51['secure']}")
```

### 3. Performance Evaluation

```python
from performance_evaluation import UMAPEPerformanceEvaluator

evaluator = UMAPEPerformanceEvaluator()
report = evaluator.generate_report()

print(f"Computation: {report['computation']['total_time_ms']}ms")
print(f"Communication: {report['communication']['total_bits']} bits")
print(f"Energy: {report['computation']['total_energy_mj']}mJ")
```

## Protocol Details

### System Model

**Four main entities:**

1. **Trusted Authority (TA)** - System setup and registration
2. **Vehicles (Vi)** - Mobile nodes initiating authentication
3. **UAVs (Uk)** - Aerial relays assisting authentication
4. **RSUs (Rj)** - Road-side units as edge nodes

### Authentication Flow

```
Step 1: Vehicle → UAV  (M1)
  Vehicle generates random a1
  Computes AV1 = a1*G, AV2 = h(A4||UID_k||T1), AV3 = AV2*a1 + c
  
Step 2: UAV verifies Vehicle
  Checks: AV3*G = AV2*AV1 + A3
  If verified, generates a2
  
Step 3: UAV → RSU  (M2)
  Computes AU1 = a2*G, AU2 = UID_k ⊕ b, AU3 = h(A2||b||T2)
  
Step 4: RSU verifies UAV
  Checks: AU3 = h(h(UID_k||A1||b)||b||T2)
  If verified, generates a3
  
Step 5: RSU → UAV  (M3)
  Computes AR1 = a3*G, AR2 = a3*AU1, AR3 = h(UID_k||AR2||T3), AR4 = a3*AV1
  
Step 6: UAV verifies RSU
  Checks: AR3 = h(UID_k||a2*AR1||T3)
  If verified, computes SK_U = h(UID_k||a2*AV1||AR4)
  
Step 7: UAV → Vehicle  (M4)
  Sends AR1, AU1, AU4 = h(SK_U||UID_k||T4)
  
Step 8: Vehicle verifies UAV and derives SK
  Checks: AU4 = h(SK_V||UID_k||T4)
  Computes SK_V = h(UID_k||a1*AU1||a1*AR1)
  
✓ Mutual authentication complete
✓ Session key agreed: SK_U == SK_V
```

### Cryptographic Parameters

- **Curve:** NIST P-256 (secp256r1)
- **Hash Function:** SHA-256 (256-bit output)
- **Key Size:** 256 bits
- **Timestamp Window:** ±5 seconds
- **ECC Point Size:** 65 bytes (uncompressed)

## Security Properties

### Verified Properties (11/11)

1. **Anonymity** - Entity identities hidden in protocol messages
2. **Untraceability** - Multiple protocol runs cannot be linked
3. **Mutual Authentication** - All entities verify each other
4. **Unlinkability** - Forged messages are rejected
5. **Secure Session Key** - Session keys protected by ECDLP hardness
6. **Replay Attack Resistance** - Timestamps prevent replays
7. **Impersonation Attack Resistance** - Cannot forge credentials
8. **MITM Attack Resistance** - Interception detected via verification
9. **DoS Attack Resistance** - Early validation rejects malicious messages
10. **Forward Secrecy** - Past sessions secure even if long-term key compromised
11. **Short-term Leakage Resistance** - Single ephemeral leak doesn't compromise SK

### Threat Model

The protocol resists against:

- Eavesdropping
- Data integrity violations
- Man-in-the-middle (MITM) attacks
- Replay attacks
- Denial-of-Service (DoS)
- Impersonation attacks
- Password guessing attacks
- Session key disclosure
- Secret leakage
- De-synchronization attacks

### Formal Verification

**Theorem 5.1 (Semantic Security):**
```
APr(Y) ≤ Q²h/(2^(l-1)) + (Qs+Qe)²/(2q) + 2(AECC(t) + max{C'·Q's, Qs/|D|})
```
Proves session key is semantically secure under Random Oracle Model.

**Theorem 5.2 (Forward Secrecy):**
Proves compromise of long-term key doesn't affect previous session keys.

**Scyther Tool Verification:**
- Protocol verified using Scyther automatic verification tool
- All security goals achieved (✓ PASSED)

## Performance Metrics

### Computation Cost

| Metric | Value |
|--------|-------|
| Total Operations | 9 ECC scalar mult + 1 point add + 10 hashes |
| Total Time | 4.26 ms |
| Total Energy | 7.882 mJ |
| Reduction vs. SOTA | 45.80% (computation), 45.05% (energy) |

### Communication Cost

| Message | Size (bytes) | Size (bits) |
|---------|-------------|------------|
| M1 (Vehicle → UAV) | 137 | 1096 |
| M2 (UAV → RSU) | 202 | 1616 |
| M3 (RSU → UAV) | 137 | 1096 |
| M4 (UAV → Vehicle) | 170 | 1360 |
| **Total** | **646** | **5168** |

### Storage Cost

| Entity | Permanent (bytes) | Per Session (bytes) |
|--------|-----------------|-------------------|
| Vehicle | 64 | 128 |
| UAV | 96 | 96 |
| RSU | 64 | 64 |

### Comparison with State-of-the-Art

| Protocol | Year | Computation (ms) | Energy (mJ) |
|----------|------|-----------------|-----------|
| Ever [11] | 2020 | 7.85 | 14.52 |
| Jiang et al. [12] | 2020 | 8.12 | 15.08 |
| Khan et al. [13] | 2021 | 7.42 | 14.15 |
| **UMAPE** | **2025** | **4.26** | **7.882** |

**Improvement:** ~45% reduction in both computation and energy

## Running Tests

### Unit Tests

```bash
python test_umape.py
```

**Test Coverage:**
- Cryptographic primitives (hash, XOR, random generation)
- Protocol correctness (all 5 steps)
- Security property verification (11/11)
- Performance evaluation
- Integration tests (multi-entity scenarios)

### Security Analysis

```python
from security_analysis import SecurityPropertyVerifier

verifier = SecurityPropertyVerifier()
results = verifier.verify_all_properties()

for prop, result in results.items():
    print(f"{prop.value}: {'✓' if result['verified'] else '✗'}")
```

### Performance Analysis

```python
from performance_evaluation import UMAPEPerformanceEvaluator

evaluator = UMAPEPerformanceEvaluator()
report = evaluator.generate_report()

# Print detailed report
from performance_evaluation import print_report
print_report(report)
```

## Implementation Notes

### Key Design Decisions

1. **NIST P-256 ECC** - Standardized, widely supported, efficient
2. **SHA-256 Hash** - Collision-resistant, standard cryptographic practice
3. **Stateless Protocol** - No persistent state between sessions
4. **Timestamp Validation** - 5-second window prevents replay attacks
5. **Mutual Authentication** - All entities verify each other
6. **Ephemeral Values** - Fresh random values per session ensure forward secrecy

### Security Considerations

- Random values (a1, a2, a3) must be cryptographically secure
- Timestamps must be synchronized (NTP or similar)
- Entity secrets must be stored securely (HSM, secure enclave)
- Hash function must be cryptographically strong (SHA-256 ✓)
- ECC implementation must resist side-channel attacks

### Performance Optimization

- Hash operations are fast (0.0004 ms per operation)
- ECC scalar multiplication is the most expensive operation (0.4731 ms)
- Protocol minimizes ECC operations (9 total)
- Communication is kept minimal (5168 bits total)
- Storage requirements are reasonable (~200 bytes per entity)

## Deployment Considerations

### For UAV-IoV Systems

1. **Network Latency**
   - Protocol designed for high-latency networks
   - Timestamp window (5s) accommodates typical delays

2. **Bandwidth Constraints**
   - Total messages: 646 bytes
   - Suitable for cellular, WiFi, 4G/5G

3. **Computational Constraints**
   - 4.26 ms computation time
   - Suitable for resource-constrained vehicles
   - UAVs typically have more computational power

4. **Energy Constraints**
   - 7.882 mJ per session
   - Acceptable for vehicle battery (typically hours of operation)
   - UAVs benefit from 45% energy reduction

### Integration with Existing Systems

- Compatible with standard ECC libraries (OpenSSL, cryptography, etc.)
- Uses standard NIST P-256 curve
- SHA-256 available on all platforms
- Protocol is stateless and parallelizable

## Future Work

1. **Hardware Acceleration** - Use ECC hardware accelerators
2. **Multi-vehicle Authentication** - Extend to group authentication
3. **Revocation Mechanism** - Add certificate revocation
4. **Fuzzy Extractor Integration** - Support biometric authentication
5. **Quantum-resistant Variants** - Post-quantum cryptography support
6. **Real-world Deployment** - Integration with actual IoV systems

## References

**Primary Paper:**
- Ghosh, H., Das, D., & Bagchi, S. (2025). "UMAPE: A UAV-Assisted Secure Mutual Authentication Protocol using Edge-Computing for Enhanced IoV Systems." IEEE 25th International Symposium on Cluster, Cloud and Internet Computing (CCGrid).

**Related Works:**
- See security_analysis.py for comprehensive related work analysis
- Table I in original paper lists 20+ related protocols

## License

This implementation is provided as an educational resource and research implementation.

## Support

For questions or issues:
1. Check PROTOCOL_DETAILS.md for detailed specifications
2. Review test_umape.py for usage examples
3. Consult security_analysis.py for security properties
4. See performance_evaluation.py for benchmarking

## Citation

```bibtex
@inproceedings{ghosh2025umape,
  title={UMAPE: A UAV-Assisted Secure Mutual Authentication Protocol using Edge-Computing for Enhanced IoV Systems},
  author={Ghosh, Haradhan and Das, Debasis and Bagchi, Satya},
  booktitle={Proceedings of the IEEE 25th International Symposium on Cluster, Cloud and Internet Computing (CCGrid)},
  year={2025}
}
```

---

**Implementation Status:** ✅ Complete  
**Testing Status:** ✅ All tests passing  
**Security Status:** ✅ Formally verified  
**Performance Status:** ✅ Benchmarked  
**Documentation Status:** ✅ Comprehensive  
