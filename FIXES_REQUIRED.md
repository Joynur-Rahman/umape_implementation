# Required Code Fixes - Detailed Implementation Plan

## Fix 1: Add UAV Vehicle Credential Store

**File:** `src/umape_corrected.py`

**Location:** UAV.__init__() method

**Current code (line ~380):**
```python
class UAV:
    def __init__(self, uav_id: str, registration_data: Dict):
        # ...
        self.UID_k = registration_data['UID_k']
        # Protocol state
        self.a2 = None
```

**Required change:**
```python
class UAV:
    def __init__(self, uav_id: str, registration_data: Dict):
        # ...
        self.UID_k = registration_data['UID_k']
        
        # Paper credential distribution: UAV receives and stores registered vehicle A3 credentials
        # From paper Section IV: "TA sends {A3} to UAV for future computation"
        # Maps vehicle_id_bytes -> A3_point (ECC point object)
        self.registered_vehicles = {}  # vehicle credentials store
        
        # Protocol state
        self.a2 = None
```

**Add method after __init__:**
```python
    def register_vehicle_credential(self, vehicle_id: str, A3_point: 'ECCPoint'):
        """
        Register a vehicle's A3 credential with this UAV.
        
        Called during TA registration for each vehicle-UAV pair.
        From paper: "TA sends {A3} to UAV for future computation"
        
        Args:
            vehicle_id: Vehicle identifier string
            A3_point: Vehicle's registered A3 point (c*G) - ECC point object
        """
        # Canonicalize vehicle_id to 32-byte padded form (matches registration)
        vehicle_id_bytes = vehicle_id.encode('utf-8').ljust(32, b'\x00')
        self.registered_vehicles[vehicle_id_bytes] = A3_point
        logger.debug(f"UAV {self.uav_id} registered vehicle {vehicle_id} with A3 credential")
```

**Update verify_vehicle() signature:**

Old:
```python
def verify_vehicle(self, m1: Dict, vehicle_A3_point: 'ECCPoint' = None, timestamp_window: float = 5.0) -> bool:
```

New:
```python
def verify_vehicle(self, m1: Dict, vehicle_id: str, timestamp_window: float = 5.0) -> bool:
```

**Update verify_vehicle() body:**

Replace:
```python
if vehicle_A3_point is None:
    logger.error(f"  Vehicle's A3 point not provided - cannot verify authentication")
    return False
```

With:
```python
# Look up vehicle's registered A3 credential
vehicle_id_bytes = vehicle_id.encode('utf-8').ljust(32, b'\x00')
if vehicle_id_bytes not in self.registered_vehicles:
    logger.error(f"  Vehicle {vehicle_id} not registered with this UAV")
    return False
vehicle_A3_point = self.registered_vehicles[vehicle_id_bytes]
```

---

## Fix 2: Standardize UID_k Encoding

**File:** `src/umape_corrected.py`

**Problem locations:**

### Location A: TA registration (register_uav)
Current (line ~160):
```python
uav_id_bytes = uav_id.encode('utf-8')
# ...
uav_id_bytes = uav_id_bytes.ljust(32, b'\x00')  # Pads to 32 bytes
```

**Keep as-is** (this is correct, 32-byte padded)

### Location B: Vehicle Step 1 (Vehicle.initiate_authentication)
Current (line ~345):
```python
uav_id_bytes = uav_id.encode('utf-8')
self.AV2 = self.crypto_hash.hash(self.A4, uav_id_bytes, timestamp_bytes)
```

**Required change:**
```python
# Use canonical UID_k encoding: 32-byte padded (matches TA registration)
uav_id_bytes = uav_id.encode('utf-8').ljust(32, b'\x00')
self.AV2 = self.crypto_hash.hash(self.A4, uav_id_bytes, timestamp_bytes)
```

### Location C: Vehicle object initialization
Current (line ~270-280):
```python
class Vehicle:
    def __init__(self, vehicle_id: str, password: str, registration_data: Dict):
        # ...
        self.UID_k_to_verify = uav_id.encode('utf-8')  # Store for later use
```

**Required change:**
```python
# Store canonical UID_k form for protocol use
self.canonical_UID_k = None  # Will be set when initiating with specific UAV
```

Add to initiate_authentication:
```python
def initiate_authentication(self, uav_id: str) -> Dict:
    # ...
    # Store canonical UAV identity in canonical form
    self.canonical_UID_k = uav_id.encode('utf-8').ljust(32, b'\x00')
    # Use canonical form in hash
    uav_id_bytes = self.canonical_UID_k
    self.AV2 = self.crypto_hash.hash(self.A4, uav_id_bytes, timestamp_bytes)
```

---

## Fix 3: Correct M4 Message Format

**File:** `src/umape_corrected.py`

**Current code (ProtocolOrchestrator._uav_step4):**
```python
m4 = {
    'AR1': m3['AR1'],
    'AR3': AR3,
    'AR4': AR4_bytes,
    'AU4': AU4,
    'UID_k': uid_k,
    'AU1': m2['AU1'],
    'timestamp': timestamp,
    'session_key': SK_U,
}
```

**Required change - Separate transmitted message from internal state:**

```python
# M4 transmitted message format - exactly as per paper: {AR1, AU1, AU4, T4}
m4_transmitted = {
    'AR1': m3['AR1'],
    'AU1': m2['AU1'],
    'AU4': AU4,
    'timestamp': timestamp,  # T4
}

# Internal step state (not transmitted)
step4_state = {
    'session_key': SK_U,
    'AR3': AR3,
    'AR4': AR4_bytes,
    'UID_k': uid_k,
}

# Return both for protocol testing, but only m4_transmitted goes over wire
return m4_transmitted, step4_state
```

**Update _vehicle_step5() signature:**

Old:
```python
def _vehicle_step5(self, vehicle: Vehicle, m4: Dict, ta: TrustedAuthority, timestamp_window: float = 5.0):
```

New:
```python
def _vehicle_step5(self, vehicle: Vehicle, m4_transmitted: Dict, m4_state: Dict, timestamp_window: float = 5.0):
```

**Update _vehicle_step5() body:**

Replace all references to `m4` with `m4_transmitted`:
```python
# Check M4 timestamp
current_time = time.time()
if abs(current_time - m4_transmitted['timestamp']) > timestamp_window:
    return False, None

# Receive M4 components
AR1_point = vehicle.crypto_ecc.point_from_compressed(m4_transmitted['AR1'])
AU1_point = vehicle.crypto_ecc.point_from_compressed(m4_transmitted['AU1'])
AU4 = m4_transmitted['AU4']
```

Also update orchestrate() to handle both returned values:
```python
# Step 4: UAV computes session key and responds
m4_transmitted, m4_state = self._uav_step4(uav, m3, rsu.UID_k, m2, timestamp_window)
result['session_key'] = m4_state['session_key'].hex() if m4_state['session_key'] else None

# Step 5: Vehicle finalizes and verifies
m5_success, vehicle_key = self._vehicle_step5(
    vehicle, m4_transmitted, m4_state, timestamp_window
)
```

---

## Fix 4: Update Protocol Orchestrator Call Sites

**File:** `src/umape_corrected.py`

**Location:** ProtocolOrchestrator.orchestrate()

Change all calls from:
```python
uav.verify_vehicle(m1, vehicle_A3_point=vehicle.A3_point, timestamp_window=timestamp_window)
```

To:
```python
uav.verify_vehicle(m1, vehicle_id=vehicle.vehicle_id, timestamp_window=timestamp_window)
```

Add UAV credential registration during orchestration setup:
```python
# Register vehicle credential with UAV (from paper: TA sends A3 to UAV)
uav.register_vehicle_credential(vehicle.vehicle_id, vehicle.A3_point)
```

---

## Summary of Changes

### File: src/umape_corrected.py

**Changes required:**
1. UAV.__init__: Add `self.registered_vehicles = {}`
2. UAV: Add `register_vehicle_credential()` method
3. UAV.verify_vehicle(): Change signature and implementation to look up A3 from store
4. Vehicle.initiate_authentication(): Use canonical 32-byte padded UID_k
5. ProtocolOrchestrator._uav_step4(): Return tuple of (m4_transmitted, m4_state)
6. ProtocolOrchestrator._vehicle_step5(): Accept separate m4_transmitted and m4_state
7. ProtocolOrchestrator.orchestrate(): 
   - Call register_vehicle_credential() during setup
   - Update verify_vehicle() call signature
   - Handle tuple return from _uav_step4()
   - Pass separate parameters to _vehicle_step5()

### New tests required:

**File: tests/test_protocol_compliance.py** (new file)

1. Test: Vehicle credential registration flow (TA → UAV → verify)
2. Test: UID_k encoding consistency across protocol
3. Test: M4 format validation (exactly 4 transmitted fields)
4. Test: AU4 tampering rejection
5. Test: Stale M4 timestamp rejection

---

## Implementation Order

1. Add UAV credential store and registration method
2. Update verify_vehicle() to use stored credentials
3. Standardize UID_k encoding in Vehicle Step 1
4. Separate M4 transmitted format from internal state
5. Update orchestrator to coordinate new message flows
6. Add test suite for protocol compliance
7. Run all tests (should be 50+ tests)

