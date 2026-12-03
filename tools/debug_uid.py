from umape_corrected import TrustedAuthority

ta = TrustedAuthority()
ta.setup_phase()
ta.register_rsu('rsu_001')
ta.register_uav('uav_001', 'rsu_001')

uid_k_registered = ta.registered_uavs['uav_001']['UID_k']
print(f'Registered UID_k type: {type(uid_k_registered)}')
print(f'Registered UID_k value: {uid_k_registered}')
if isinstance(uid_k_registered, bytes):
    print(f'As hex: {uid_k_registered.hex()}')

# Now simulate extraction
b = ta.registered_uavs['uav_001']['b']
from crypto_serialization import UMAPESerializer
ser = UMAPESerializer()
b_bytes = ser.int_to_bytes(b)
print(f'\nb_bytes: {b_bytes.hex()}')

# AU2 = UID_k XOR b
AU2 = ser.xor(uid_k_registered, b_bytes)
print(f'AU2: {AU2.hex()}')

# Extract: UID_k = AU2 XOR b
uid_k_extracted = ser.xor(AU2, b_bytes)
print(f'\nExtracted UID_k: {uid_k_extracted}')
print(f'Match: {uid_k_registered == uid_k_extracted}')
