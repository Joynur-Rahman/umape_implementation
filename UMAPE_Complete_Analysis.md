# UMAPE: Complete Protocol Analysis and Implementation Guide

**Title:** A UAV-Assisted Secure Mutual Authentication Protocol using Edge-Computing for Enhanced IoV Systems

**Authors:** Haradhan Ghosh (NIT Durgapur), Debasis Das (IIT Jodhpur), Satya Bagchi (NIT Durgapur)

**Publication:** IEEE 25th International Symposium on Cluster, Cloud and Internet Computing (CCGrid) 2025

---

## Table of Contents

1. [System Overview](#system-overview)
2. [Complete Protocol Steps](#complete-protocol-steps)
3. [Mathematical Definitions and Cryptographic Primitives](#mathematical-definitions)
4. [Security Proofs and Formal Verification](#security-analysis)
5. [Performance Evaluation](#performance-evaluation)
6. [Implementation Parameters](#implementation-parameters)

---

## System Overview

### 1.1 System Architecture

The UMAPE protocol involves four main entities:

- **Trusted Authority (TA)**: Initializes the system, registers all entities, and reveals malicious vehicle identities
- **Vehicles (V_i)**: Equipped with On-Board Units (OBUs), initiate authentication requests
- **UAVs (U_k)**: Unmanned Aerial Vehicles providing aerial network coverage and acting as relays
- **Road Side Units (RSUs) (R_j)**: Static infrastructure acting as edge nodes, handle authentication verification

### 1.2 System Goals

The protocol is designed to achieve:

1. **Anonymity and Untraceability** - Prevent adversaries from tracking vehicle/UAV movements
2. **Mutual Authentication** - All entities verify each other's legitimacy
3. **Unlinkability** - Prevent linking messages across different sessions
4. **Secure Session Key** - Establish shared keys for encrypted communication
5. **Attack Resistance** - Defend against replay, impersonation, DoS, and de-synchronization attacks
6. **Short-term Secret Leakage Resistance** - Session keys remain secure even if temporary secrets leak
7. **Forward Secrecy** - Past session keys remain secure if current keys are compromised
8. **Formal Security** - Mathematically proven security properties

### 1.3 Threat Model

The protocol assumes an adversary capable of:

- **Eavesdropping** - Intercepting and monitoring communications
- **Data Integrity Violations** - Altering data in transit
- **Man-in-the-Middle (MIM) Attacks** - Intercepting and manipulating communications
- **Replay Attacks** - Capturing and replaying legitimate messages
- **Denial of Service (DoS) Attacks** - Flooding network with malicious traffic
- **Impersonation Attacks** - Spoofing legitimate entities

---

## Complete Protocol Steps

### 2.1 Setup Phase

The Trusted Authority initializes the system:

1. **Elliptic Curve Selection**: Let E_c(m, n) be an elliptic curve defined over finite field F_p
2. **Group Selection**: TA chooses a group on E_c(m, n)
3. **Secret Key Generation**: TA selects secret value s ∈ F*_p and computes public key S = sG
4. **Hash Function**: TA selects cryptographic hash function h(·)
5. **Public Parameters**: System parameters are published as: **parm** = {p, Gr, G, S, h(·)}

Where:
- p: Prime field modulus
- Gr: Group order
- G: Generator point (base point of the elliptic curve)
- S: Public key of TA
- h(·): Cryptographic hash function

### 2.2 Registration Phase

#### 2.2.1 RSU Registration

**Input**: RSU identity RID_j

**Process**:
1. RSU R_j selects its identity RID_j
2. RSU sends RID_j to TA via secure channel
3. TA generates random number a ∈ F*_p
4. TA computes: **A_1 = h(s || RID_j || a)**
5. TA sends A_1 to RSU
6. RSU stores A_1 locally

**Stored at RSU**: {A_1, b}

#### 2.2.2 UAV Registration

**Input**: UAV identity UID_k

**Process**:
1. UAV U_k selects its identity UID_k
2. UAV sends UID_k to TA via secure channel
3. TA generates random number b ∈ F*_p
4. TA computes: **A_2 = h(UID_k || A_1 || b)**
5. TA sends {A_2, b} to UAV
6. TA sends b to RSU R_j
7. UAV and RSU store their respective values

**Stored at UAV**: {A_2, A_3, b}
**Additional sent to UAV**: A_3 (computed during vehicle registration)

#### 2.2.3 Vehicle Registration

**Input**: Vehicle identity VID_i, Vehicle password VPW_i

**Process**:
1. Vehicle V_i selects identity VID_i and password VPW_i
2. Vehicle sends {VID_i, VPW_i} to TA via secure channel
3. TA generates random number c ∈ F*_p
4. TA computes:
   - **A_3 = c·G** (Elliptic curve point)
   - **A_4 = h(VID_i || VPW_i || s)**
5. TA sends {c, A_4} to vehicle
6. TA sends A_3 to UAV U_k

**Stored at Vehicle**: {A_4, c}

### 2.3 Authentication and Key-Exchange Phase (All 5 Steps)

This is the core of the UMAPE protocol with mutual authentication.

#### **Step 1: Vehicle → UAV (Initial Request)**

**Timing**: Vehicle V_i enters UAV U_k coverage area at time T_1

**Vehicle V_i Computation**:
1. Receives broadcast identity UID_k from UAV
2. Generates random number a_1 ∈ F*_p
3. Computes at time T_1:
   - **AV_1 = a_1·G** (Elliptic curve scalar multiplication)
   - **AV_2 = h(A_4 || UID_k || T_1)** (Hash with vehicle credential)
   - **AV_3 = AV_2·a_1 + c** (Scalar multiplication and addition)
4. Sends message: **M_1 = {AV_1, AV_2, AV_3, T_1}** to UAV U_k

**Message Size**: 320 + 160 + 160 + 32 = **832 bits**

#### **Step 2: UAV Verification and UAV → RSU**

**Timing**: UAV U_k receives M_1 at time T_2

**UAV U_k Verification**:
1. Check timestamp freshness: Verify T_1 is within acceptable time window
2. Verify vehicle authenticity using stored A_3:
   - Check: **AV_3·G ?= AV_2·AV_1 + A_3**
   - If equality holds → V_i is authenticated
   - If not → Terminate authentication

**UAV U_k Computation** (if verification succeeds):
1. Generates random number a_2 ∈ F*_p
2. Computes at time T_2:
   - **AU_1 = a_2·G** (Elliptic curve scalar multiplication)
   - **AU_2 = UID_k ⊕ b** (XOR with pre-shared value)
   - **AU_3 = h(A_2 || b || T_2)** (Hash verification)
3. Sends message: **M_2 = {AV_1, AU_1, AU_2, AU_3, T_2}** to RSU R_j

**Message Size**: 320 + 320 + 160 + 160 + 32 = **992 bits**

#### **Step 3: RSU Verification and RSU → UAV**

**Timing**: RSU R_j receives M_2 at time T_3

**RSU R_j Verification**:
1. Check timestamp freshness: Verify T_2 is within acceptable time window
2. Extract UID_k from encrypted message:
   - **UID_k = AU_2 ⊕ b** (XOR recovery using stored b)
3. Compute verification hash:
   - **A'_2 = h(UID_k || A_1 || b)**
4. Verify UAV authenticity:
   - Check: **AU_3 ?= h(A'_2 || b || T_2)**
   - If equality holds → U_k is authenticated
   - If not → Terminate authentication

**RSU R_j Computation** (if verification succeeds):
1. Generates random number a_3 ∈ F*_p
2. Computes at time T_3:
   - **AR_1 = a_3·G** (Elliptic curve scalar multiplication)
   - **AR_2 = a_3·AU_1** (Elliptic curve point multiplication)
   - **AR_3 = h(UID_k || AR_2 || T_3)** (Hash for verification)
   - **AR_4 = a_3·AV_1** (For session key derivation)
3. Sends message: **M_3 = {AR_1, AR_3, AR_4, T_3}** to UAV U_k

**Message Size**: 320 + 160 + 320 + 32 = **832 bits**

#### **Step 4: UAV Verification and UAV → Vehicle**

**Timing**: UAV U_k receives M_3 at time T_4

**UAV U_k Verification**:
1. Check timestamp freshness: Verify T_3 is within acceptable time window
2. Compute verification value:
   - **AR'_2 = a_2·AR_1** (Using stored a_2 and received AR_1)
3. Verify RSU authenticity:
   - Check: **AR_3 ?= h(UID_k || AR'_2 || T_3)**
   - If equality holds → R_j is authenticated
   - If not → Terminate authentication

**UAV U_k Session Key Generation** (if verification succeeds):
1. Computes session key:
   - **SK_U = h(UID_k || a_2·AV_1 || AR_4)** (Hash with shared secrets)
   - Note: AR_4 = a_3·AV_1 from RSU
   - So: a_2·AV_1 = a_2·a_1·G (using AV_1 = a_1·G)
2. Computes message for vehicle:
   - **AU_4 = h(SK_U || UID_k || T_4)** (Hash for mutual authentication)
3. Sends message: **M_4 = {AR_1, AU_1, AU_4, T_4}** to vehicle V_i

**Message Size**: 320 + 320 + 160 + 32 = **832 bits**

#### **Step 5: Vehicle Verification and Session Key Agreement**

**Timing**: Vehicle V_i receives M_4 at time T_4

**Vehicle V_i Verification**:
1. Check timestamp freshness: Verify T_4 is within acceptable time window
2. Compute verification value:
   - **AR'_4 = a_1·AR_1** (Using stored a_1 and received AR_1)
   - Note: AR_1 = a_3·G
   - So: AR'_4 = a_1·a_3·G
3. Verify UAV authenticity and compute session key:
   - **SK_V = h(UID_k || a_1·AU_1 || AR'_4)**
   - Note: AU_1 = a_2·G (from UAV)
   - So: a_1·AU_1 = a_1·a_2·G
   - And: AR'_4 = a_1·a_3·G
4. Verify message:
   - Check: **AU_4 ?= h(SK_V || UID_k || T_4)**
   - If equality holds → U_k is authenticated

**Session Key Agreement**:

If all verifications succeed, both parties have established the same session key:

**SK_U = SK_V = h(UID_k || a_1·a_2·G || a_1·a_3·G)**

This is because:
- a_2·AV_1 = a_2·a_1·G = a_1·AU_1
- a_3·AV_1 = a_1·a_3·G = a_1·AR_1 = AR'_4

### 2.4 Protocol Message Flow Summary

```
Vehicle (V_i)              UAV (U_k)              RSU (R_j)
   |                         |                       |
   |------ M_1 ------>       |                       |
   |      {AV1,AV2,AV3,T1}   |                       |
   |                         |                       |
   |                    [Verify V_i]                |
   |                         |                       |
   |                    |------ M_2 ------>          |
   |                    |  {AV1,AU1,AU2,AU3,T2}    |
   |                    |                      [Verify U_k]
   |                    |                      [Compute AR_i]
   |                    |<----- M_3 --------|
   |                    |   {AR1,AR3,AR4,T3}|
   |                    |                       |
   |              [Verify R_j]                    |
   |            [Generate SK_U]                   |
   |                    |                       |
   |<----- M_4 ---------|
   |   {AR1,AU1,AU4,T4} |
   |                    |
[Verify U_k]            |
[Generate SK_V]         |
   |                    |
Mutual Authentication Achieved
Session Key: SK_U = SK_V
```

---

## Mathematical Definitions and Cryptographic Primitives

### 3.1 Elliptic Curve Cryptography (ECC)

#### Elliptic Curve Equation

An elliptic curve E_p(m, n) over finite field F_p is defined by:

**y² = x³ + mx + n (mod p)**

Where:
- **p**: Large prime number (field modulus)
- **m, n ∈ F_p**: Curve parameters such that **4m³ + 27n² ≢ 0 (mod p)**
- **x, y ∈ F_p**: Coordinates of points on the curve

#### Fundamental Operations

**1. Point Addition (P + Q = R)**

Given two distinct points P(x₁, y₁) and Q(x₂, y₂) on the curve:

```
λ = (y₂ - y₁) / (x₂ - x₁) mod p
x₃ = λ² - x₁ - x₂ mod p
y₃ = λ(x₁ - x₃) - y₁ mod p
R = (x₃, y₃)
```

**2. Point Doubling (2P = R)**

For point P(x, y) on the curve:

```
λ = (3x² + m) / (2y) mod p
x₃ = λ² - 2x mod p
y₃ = λ(x - x₃) - y mod p
R = (x₃, y₃)
```

**3. Scalar Multiplication (k·P)**

For scalar k and point P, compute k·P through repeated point additions.

Execution time: **T_ecm = 0.4731 ms** (from Python implementation)

#### ECC Security Problems (Hard Problems)

**Elliptic Curve Discrete Logarithm Problem (ECDLP):**

Given two points P and Q on E_p(m, n) such that Q = t·P where t ∈ F*_p, it is computationally infeasible to determine t in polynomial time.

**Elliptic Curve Diffie-Hellman Problem (ECDHP):**

Given points P, t·P, u·P on E_p(m, n), it is computationally infeasible to analytically determine t·u·P in polynomial time.

**Security Assumption**: Both ECDLP and ECDHP are computationally hard, forming the basis of UMAPE's security.

### 3.2 Hash Function

**Definition**: Cryptographic hash function h(·)

**Properties**:
- **Deterministic**: h(x) always produces same output for same input
- **One-way**: Computationally infeasible to find input given output
- **Collision-resistant**: Computationally infeasible to find x ≠ y where h(x) = h(y)
- **Avalanche effect**: Small input change produces drastically different output

**Output Size**: 160 bits (standard for UMAPE)

**Execution time**: **T_h = 0.0004 ms** (negligible)

**Used in protocol for**:
- Creating commitments to secrets
- Deriving session keys
- Verification hashes
- Anonymization

### 3.3 XOR Operation

**Definition**: Bitwise Exclusive-OR operation (⊕)

**Properties**:
- **Self-inverse**: a ⊕ b ⊕ b = a
- **Commutative**: a ⊕ b = b ⊕ a
- **Associative**: (a ⊕ b) ⊕ c = a ⊕ (b ⊕ c)

**Used in protocol**:
- UAV identity encryption: AU_2 = UID_k ⊕ b
- UAV identity recovery: UID_k = AU_2 ⊕ b

### 3.4 Concatenation

**Definition**: String concatenation operation (||)

**Used in protocol**: Combining multiple values before hashing

**Examples**:
- h(s || RID_j || a)
- h(UID_k || a_2·AV_1 || AR_4)

### 3.5 Cryptographic Operation Timing

| Operation | Abbreviation | Time (ms) | Description |
|-----------|--------------|-----------|-------------|
| ECC Point Addition | T_eca | 0.002527 | Adding two elliptic curve points |
| ECC Scalar Multiplication | T_ecm | 0.4731 | Multiplying scalar with point |
| PUF Operation | T_puf | 0.0005 | Physical Unclonable Function (not used in core protocol) |
| Hash Function | T_h | 0.0004 | Cryptographic hash computation |
| Encryption/Decryption | T_E/D | 0.0106 | Symmetric encryption/decryption |

---

## Security Analysis

### 4.1 Formal Security Proof Using Random Oracle Model

#### Random Oracle Model (RO) Framework

The RO model is used to analyze protocol security against adversary Y capable of:
- Eavesdropping on all communications
- Intercepting and modifying messages
- Sending arbitrary queries and receiving responses

#### Formal Security Collections

Let:
- **C^t_Vi**: Collection of vehicles
- **C^t_Uk**: Collection of UAVs
- **C^t_Rj**: Collection of RSUs
- **C_t**: Union of all participants (functions as oracle)

#### Oracle Queries Available to Adversary

1. **Execute(C^t_Vi, C^t_Uk, C^t_Rj)**: Access to exchanged messages
2. **Send(C^t, Message)**: Send arbitrary messages to entities
3. **Reveal(C_i)**: Obtain session keys and secret keys where C_i ∈ {V_i, U_k, R_j}
4. **Test(C^t)**: Test semantic security of session keys
5. **Hash(x, h(x))**: Query hash function with input and output

#### Main Security Theorem

**Theorem 5.1 (Semantic Security of Session Key)**

Let Q_s, Q_e, Q_h be the Send, Execute, and Hash oracle query counts respectively, and A_ECC(t) be the success probability of adversary Y with time t to solve ECDLP/ECDHP without secret key.

The probability of adversary Y breaking the semantic security of UMAPE is bounded by:

```
APr(Y) ≤ Q²_h/(2^(l-1)) + (Q_s + Q_e)²/(2q) + 2(A_ECC(t) + max{C'·Q^S'_s, Q_s/|D|})
```

Where:
- **l**: Length of hash output (160 bits)
- **q**: Number of queries
- **|D|**: Size of password dictionary
- **C', S'**: Zipf's law parameters for password distribution

#### Proof Strategy (Game-Based Proof)

**Game gm_0 (Real Attack):**
```
APr(Y) = 2·Pr[S_0] - 1
```
Simulates actual protocol execution with eavesdropping adversary.

**Game gm_1 (Send/Execute Queries):**
```
Pr[S_1] = Pr[S_0]
```
Incorporates Send and Execute query simulations with identical transcript distribution.

**Game gm_2 (Hash Query Collisions):**
```
|Pr[S_2] - Pr[S_1]| ≤ (Q_s + Q_e)²/(2q) + Q²_h/(2^(l+1))
```
Random numbers a_1, a_2, a_3 are selected independently. By birthday problem:
- Collision probability in messages: (Q_s + Q_e)²/(2q)
- Hash collision probability: Q²_h/(2^(l+1))

**Game gm_3 (Session Key Computation):**
```
|Pr[S_4] - Pr[S_3]| ≤ A_ECC(t)
```
Adversary attempts to compute:
- SK_V = h(UID_k || a_1·AU_1 || AR'_4), or
- SK_U = h(UID_k || a_2·AV_1 || AR_4)

To compute a_1·AU_1 or a_2·AV_1, adversary must obtain a_1 or a_2 (randomly generated by V_i and U_k). This requires solving ECDHP, which is computationally hard.

**Game gm_4 (Identifier/Password Guessing):**
```
|Pr[S_5] - Pr[S_4]| ≤ max{C'·Q^S'_s, Q_s/|D|}
```
Adversary attempts to guess identities and passwords. By Zipf's law, success probability is negligible.

**Final Bound (Combining all games):**
```
Pr[S_4] = 1/2  (random guessing)

APr(Y) ≤ Q²_h/(2^(l-1)) + (Q_s + Q_e)²/(2q) + 2(A_ECC(t) + max{C'·Q^S'_s, Q_s/|D|})
```

#### Session Key Agreement Theorem

**Theorem 5.2 (Session Key Agreement)**

After mutual authentication between U_k and V_i:

**SK_U = SK_V**

**Proof:**

In Step 4, UAV computes:
```
SK_U = h(UID_k || a_2·AV_1 || AR_4)
where:
  - AV_1 = a_1·G
  - AR_4 = a_3·AV_1 = a_3·a_1·G
  - a_2·AV_1 = a_2·a_1·G
```

In Step 5, Vehicle computes:
```
SK_V = h(UID_k || a_1·AU_1 || AR'_4)
where:
  - AU_1 = a_2·G
  - AR_1 = a_3·G
  - AR'_4 = a_1·AR_1 = a_1·a_3·G
  - a_1·AU_1 = a_1·a_2·G
```

By ECC properties:
```
a_2·AV_1 = a_2·a_1·G = a_1·AU_1 ✓
AR_4 = a_3·a_1·G = a_1·a_3·G = AR'_4 ✓
```

Therefore: **SK_U = SK_V** ✓

### 4.2 Formal Verification Using Scyther Tool

#### Scyther Tool Overview

**Scyther** is a formal verification tool for cryptographic protocols that:
- Performs unbounded verification
- Provides efficient automated analysis
- Automatically detects attacks
- Visualizes attacks graphically

#### Protocol Description for Scyther

The UMAPE protocol is specified in Scyther's protocol description language and includes:
- Entity roles: Vehicle, UAV, RSU, TA
- Communication patterns: Message sends and receives
- Verification conditions: Authenticity checks
- Security properties to verify

#### Verification Results

**Result**: ✓ **PASSED - All Security Properties Verified**

The Scyther tool analysis confirms that UMAPE satisfies:
- **Authentication**: Mutual authentication between all entities verified
- **Confidentiality**: Session key confidentiality guaranteed
- **Data Integrity**: No message tampering detected
- **No Automatic Attack Generation**: Tool unable to generate counterexample attacks

### 4.3 Heuristic Security Analysis

#### 4.3.1 Mutual Authentication

**Mechanism**:
1. U_k verifies V_i: **AV_3·G ?= AV_2·AV_1 + A_3**
2. R_j verifies U_k: **AU_3 ?= h(A'_2 || b || T_2)**
3. U_k verifies R_j: **AR_3 ?= h(UID_k || AR'_2 || T_3)**
4. V_i verifies U_k: **AU_4 ?= h(SK_V || UID_k || T_4)**

**Security Guarantee**: Each entity cryptographically verifies others using unique secrets.

#### 4.3.2 Anonymity and Untraceability

**Mechanism**:
- Actual identities not transmitted in messages
- Temporary pseudonyms derived through hashing
- Each message includes:
  - Timestamps (freshness)
  - Random numbers (uniqueness per session)
  - Hash values (non-linkability)

**Attack Resistance**:
- Adversary cannot track vehicles/UAVs across sessions
- Each session produces different message patterns
- Timestamps prevent old message replay

#### 4.3.3 Unlinkability

**Mechanism**:
- Unique random numbers (a_1, a_2, a_3) per session
- Different hash values for each authentication
- ECC point values change each session

**Property**: Messages from same entity across different sessions are unlinkable.

#### 4.3.4 Replay Attack Resistance

**Mechanism**:
1. Timestamps (T_1, T_2, T_3, T_4) in every message
2. Freshness verification: Check T_i is within acceptable window
3. Random numbers (a_1, a_2, a_3) in computations
4. Hash functions prevent replay of old messages

**Attack Prevention**:
- Adversary captures M_1 at time T_1
- Later replay of M_1: RSU checks T_1, finds it stale
- Authentication fails

#### 4.3.5 Impersonation Attack Resistance

**Mechanism**:
To impersonate Vehicle V_i, adversary must:
1. Forge AV_1, AV_2, AV_3
2. Know: a_1 (randomly selected by V_i), c (long-term secret)
3. Satisfy: **AV_3·G ?= AV_2·AV_1 + A_3**

**Mathematical Barrier**:
- AV_1 = a_1·G publicly known
- To forge AV_3, need: AV_3 = AV_2·a_1 + c
- Computing a_1 from AV_1 requires solving ECDLP (computationally hard)
- Computing c without knowledge of VID_i and VPW_i is infeasible

#### 4.3.6 Man-in-the-Middle (MIM) Attack Resistance

**Mechanism**:
- Mutual authentication prevents entity spoofing
- Hash verification at each step detects tampering
- Random numbers and timestamps prevent message reuse

**Attack Prevention**:
- Adversary intercepts M_1, attempts modification
- Changes AV_3 to AV'_3
- UAV verification fails: **AV'_3·G ≠ AV_2·AV_1 + A_3**
- Authentication terminates

#### 4.3.7 Denial of Service (DoS) Attack Resistance

**Mechanism**:
1. Random numbers and timestamps in verification
2. Hash function and ECC verify legitimacy
3. Invalid messages rejected immediately

**Attack Prevention**:
- Adversary floods network with crafted messages
- Each message checked: timestamp valid? hash correct?
- Invalid messages dropped
- Legitimate traffic continues

#### 4.3.8 De-synchronization Attack Resistance

**Mechanism**:
- Protocol does NOT modify stored values during authentication
- No shared secrets between V_i and U_k updated
- No state synchronization required

**Property**: Even if previous authentication fails, next authentication proceeds independently.

#### 4.3.9 Session Key Disclosure Resistance

**Mechanism**:
Session key: **SK_U/V = h(UID_k || a_2·a_1·G || a_3·a_1·G)**

**Public Information**:
- UID_k (but anonymized)
- AV_1 = a_1·G
- AU_1 = a_2·G
- AR_1 = a_3·G

**Secret Information**:
- a_1, a_2, a_3 (randomly generated, never transmitted)

**Attack Prevention**:
- To compute session key, need a_1·a_2 or a_1·a_3
- Computing a_1 from AV_1 requires solving ECDLP
- Computing a_2 from AU_1 requires solving ECDLP
- Both computationally infeasible

#### 4.3.10 Forward Secrecy

**Mechanism**:
- Session key uses ephemeral random values (a_1, a_2, a_3)
- Each session generates new random values
- Session key depends on ECDHP (computationally hard)

**Property**: 
- Even if long-term secrets (s, c) compromised
- Past session keys remain secure (derived from random values)
- Each session independent

#### 4.3.11 Short-term Secret Leakage Resistance

**Mechanism**:
If adversary obtains short-term secrets {a_1, a_2, a_3}:

1. Cannot compute long-term secrets (s, c) due to hash function one-wayness
2. Cannot derive past session keys without knowing all values
3. Cannot predict future session keys (new random values generated)

**Mathematical Basis**: Hash function properties and ECDHP intractability.

#### Security Features Comparison Table

| Security Property | UMAPE | Status |
|------------------|-------|--------|
| Replay Attack | ✓ | Resistant |
| Mutual Authentication | ✓ | Achieved |
| Forward Secrecy | ✓ | Provided |
| Anonymity | ✓ | Preserved |
| MIM Attack | ✓ | Resistant |
| DoS Attack | ✓ | Resistant |
| De-synchronization | ✓ | Resistant |
| Unlinkability | ✓ | Maintained |
| Session Key Disclosure | ✓ | Resistant |
| Impersonation Attack | ✓ | Resistant |
| Short-term Secret Attack | ✓ | Resistant |
| Formal Analysis | FA2+FA5 | RO Model + Scyther |

Legend: FA2=RO Model, FA5=Scyther Tool

---

## Performance Evaluation

### 5.1 Computational Efficiency

#### 5.1.1 Execution Times of Cryptographic Operations

Measured on: Windows 11 Pro, Intel i5-13500 2.50GHz, 16GB RAM

| Cryptographic Operation | Abbreviation | Time (ms) | Description |
|------------------------|--------------|-----------|-------------|
| ECC Point Addition | T_eca | 0.002527 | Adding two curve points |
| ECC Scalar Multiplication | T_ecm | 0.4731 | Scalar × curve point |
| Hash Function | T_h | 0.0004 | Hash computation |
| Total per entity | - | - | Sum of operations |

#### 5.1.2 Computation Breakdown by Entity

**Vehicle V_i**:
- Step 1: 1 T_ecm + 2 T_h = 1(0.4731) + 2(0.0004) = **0.4739 ms**

**UAV U_k**:
- Step 2: 1 T_ecm + 1 T_eca + 2 T_h = 1(0.4731) + 1(0.002527) + 2(0.0004) = **0.4761 ms**
- Step 4: 1 T_ecm + 2 T_h = 1(0.4731) + 2(0.0004) = **0.4739 ms**
- Subtotal: **0.95 ms**

**RSU R_j**:
- Step 3: 1 T_ecm + 1 T_eca + 2 T_h = 1(0.4731) + 1(0.002527) + 2(0.0004) = **0.4761 ms**

**Total Computation Cost for UMAPE**:
```
9 T_ecm + 1 T_eca + 10 T_h = 9(0.4731) + 1(0.002527) + 10(0.0004)
                             = 4.2579 + 0.002527 + 0.004
                             = 4.264427 ms ≈ 4.26 ms
```

#### 5.1.3 Comparative Analysis

| Protocol | Computation (ms) | Reduction vs. Proposed |
|----------|-----------------|----------------------|
| Miao et al. [6] | 4.9527 | 13.3% more |
| Meng et al. [26] | 8.5182 | 97.9% more |
| Xie et al. [27] | 8.5242 | 98.0% more |
| Wang et al. [10] | 4.7455 | 11.3% more |
| Bagga et al. [3] | 5.2180 | 22.3% more |
| Wang et al. [7] | 5.6995 | 33.6% more |
| **Proposed UMAPE** | **4.264** | **Baseline** |

**Average Reduction**: UMAPE reduces computation overhead by **45.80%** compared to state-of-the-art

### 5.2 Communication Overhead

#### 5.2.1 Bit Length Standards

Standard parameter sizes (from literature):
- Hash output: 160 bits
- Identity: 160 bits
- Timestamp: 32 bits
- ECC point: 320 bits
- Random nonce: 160 bits
- XOR result: 160 bits

#### 5.2.2 Message Size Breakdown

| Message | From | To | Contents | Size (bits) |
|---------|------|-----|----------|------------|
| M_1 | V_i | U_k | {AV_1, AV_2, AV_3, T_1} | 320+160+160+32 = **832** |
| M_2 | U_k | R_j | {AV_1, AU_1, AU_2, AU_3, T_2} | 320+320+160+160+32 = **992** |
| M_3 | R_j | U_k | {AR_1, AR_3, AR_4, T_3} | 320+160+320+32 = **832** |
| M_4 | U_k | V_i | {AR_1, AU_1, AU_4, T_4} | 320+320+160+32 = **832** |

**Total Communication**: 832 + 992 + 832 + 832 = **3488 bits**

#### 5.2.3 Comparative Analysis

| Protocol | Communication (bits) | Reduction vs. Proposed |
|----------|-------------------|----------------------|
| Miao et al. [6] | 3872 | 10.0% more |
| Meng et al. [26] | 2880 | 17.4% less* |
| Xie et al. [27] | 3392 | 2.8% less* |
| Wang et al. [10] | 2432 | 30.3% less* |
| Bagga et al. [3] | 4032 | 15.5% more |
| Wang et al. [7] | 4864 | 39.5% more |
| **Proposed UMAPE** | **3488** | **Baseline** |

*Note: Lower communication but higher security/computation trade-offs

### 5.3 Storage Overhead

#### 5.3.1 Storage Requirements by Entity

**Vehicle V_i Storage**:
- {A_4, c}
- Size: 160 bits (hash) + 160 bits (scalar) = **320 bits**

**UAV U_k Storage**:
- {A_2, A_3, b, UID_k}
- Size: 160 (hash) + 160 (point) + 160 (scalar) + 160 (identity) = **640 bits**
- With point compression: 160 + 160 + 160 + 160 = **640 bits**

**RSU R_j Storage**:
- {A_1, b}
- Size: 160 bits (hash) + 160 bits (scalar) = **320 bits**

**Total Storage**: 320 + 640 + 320 + 160 (UID_k sent separately) = **1440 bits**

Breakdown:
- Vehicle: 320 bits
- UAV: 640 bits
- RSU: 320 bits (includes UID_k: 160 bits to RSU)

#### 5.3.2 Comparative Analysis

| Protocol | Storage (bits) | Efficiency |
|----------|------------|-----------|
| Miao et al. [6] | 2016 | Higher storage |
| Meng et al. [26] | 1920 | Higher storage |
| Xie et al. [27] | 1280 | Lower storage* |
| Wang et al. [10] | 800 | Lowest storage* |
| Bagga et al. [3] | 1440 | Same as UMAPE |
| Wang et al. [7] | 1600 | Higher storage |
| **Proposed UMAPE** | **1440** | **Optimal balance** |

*Note: Protocols with lower storage suffer from security vulnerabilities

### 5.4 Energy Efficiency

#### 5.4.1 Energy Consumption Model

Energy overhead calculated using methodology from literature:

**Computation Energy**: E_comp = Computation time × Power consumption
**Communication Energy**: E_comm = Message size × Energy per bit

#### 5.4.2 UMAPE Energy Analysis

**Computation Energy** (5.5712 mJ):
- 9 T_ecm: 9 × 0.4731 × (power factor)
- 1 T_eca: 1 × 0.002527 × (power factor)
- 10 T_h: 10 × 0.0004 × (power factor)

**Communication Energy** (2.3108 mJ):
- 3488 bits total transmission
- Energy per bit = 2.3108 / 3488 ≈ 0.000663 mJ/bit

**Total UMAPE Energy Overhead**: **7.882 mJ**

#### 5.4.3 Comparative Analysis

| Protocol | Energy (mJ) | Reduction vs. Proposed |
|----------|-----------|----------------------|
| Miao et al. [6] | 11.3307 | 43.5% more |
| Meng et al. [26] | 13.2272 | 67.8% more |
| Xie et al. [27] | 13.388 | 69.7% more |
| Wang et al. [10] | 7.81082 | 0.9% less* |
| Bagga et al. [3] | 8.5806 | 8.9% more |
| Wang et al. [7] | 10.6557 | 35.1% more |
| **Proposed UMAPE** | **7.882** | **Baseline** |

*Note: Wang et al. [10] slightly lower but vulnerable to attacks

**Average Energy Reduction**: UMAPE achieves **45.05%** less energy overhead than state-of-the-art

### 5.5 Performance Summary

| Metric | UMAPE | Improvement |
|--------|-------|------------|
| Computation | 4.26 ms | 45.80% reduction |
| Communication | 3488 bits | Competitive |
| Storage | 1440 bits | Optimal for security level |
| Energy | 7.882 mJ | 45.05% reduction |
| Security Features | 11/11 | 100% coverage |

---

## Implementation Parameters

### 6.1 System Parameters

**Elliptic Curve**: NIST P-256 (Recommended)
```
Curve Equation: y² = x³ - 3x + b (mod p)
Prime Field: p = 2²⁵⁶ - 2²²⁴ + 2¹⁹² + 2⁹⁶ - 1
Generator: G (256-bit point)
Order: n = FFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551
```

**Hash Function**: SHA-256
```
Output Size: 256 bits (can use first 160 bits for compatibility)
Collision Resistant: Computationally secure
```

### 6.2 Parameter Values

| Parameter | Value | Type | Description |
|-----------|-------|------|-------------|
| p | 2^256-2^224+... | Prime | Field modulus |
| s | Random ∈ F*_p | Secret | TA's secret key |
| S | s·G | Public | TA's public key |
| G | Fixed point | Public | Generator point |
| Gr | n (order) | Public | Group order |
| a_1, a_2, a_3 | Random ∈ F*_p | Ephemeral | Per-session random values |
| c | Random ∈ F*_p | Long-term | Vehicle long-term secret |
| VID_i | 160 bits | Public | Vehicle identity |
| UID_k | 160 bits | Public | UAV identity |
| RID_j | 160 bits | Public | RSU identity |
| VPW_i | Variable | Secret | Vehicle password |
| T_i | 32 bits | Public | Timestamp (Unix seconds) |

### 6.3 Timestamp Freshness Window

**Recommended**: ±5 seconds (adjustable based on network latency)

Ensures:
- Protection against replay attacks
- Tolerance for network delays
- Balance between security and reliability

### 6.4 Key Sizes

| Key Type | Size (bits) | Notes |
|----------|-----------|-------|
| ECC Private Key (a_i, c, s) | 256 | NIST P-256 scalar |
| ECC Public Key (Points) | 256 | With point compression; 512 without |
| Hash Output | 256 | SHA-256 output (use first 160 for compatibility) |
| Session Key (SK) | 256 | Full SHA-256 output |
| Timestamp | 32 | Unix epoch seconds |

### 6.5 Implementation Considerations

#### 6.5.1 Random Number Generation

- Use cryptographically secure RNG (e.g., os.urandom in Python)
- Never use weak RNGs (Math.random, etc.)
- Ensure a_1, a_2, a_3 are uniformly distributed on F*_p

#### 6.5.2 Point Representation

- **Uncompressed**: 65 bytes (1 + 32 + 32)
- **Compressed**: 33 bytes (1 + 32) - Recommended for bandwidth
- **Standard**: ANSI X9.62 format

#### 6.5.3 Hash Input Formatting

```
h(x₁ || x₂ || x₃) = h(len(x₁) || x₁ || len(x₂) || x₂ || len(x₃) || x₃)
Or use:
h(x₁ || x₂ || x₃) where || is binary concatenation
```

#### 6.5.4 Recommended Libraries

**Python**:
- `ecdsa`: Pure Python ECC implementation
- `cryptography`: High-performance bindings
- `pycryptodome`: Comprehensive cryptography

**C/C++**:
- OpenSSL: Industry standard
- libsecp256k1: Bitcoin's ECC library
- MIRACL: Multi-precision arithmetic

**Java**:
- Bouncy Castle: Comprehensive crypto library
- Sun/Oracle JSSE: Standard Java crypto

#### 6.5.5 Testing and Validation

1. **Functional Testing**:
   - Verify protocol flow with correct inputs
   - Test all 5 authentication steps
   - Verify session key agreement

2. **Security Testing**:
   - Test replay attack detection
   - Test timestamp validation
   - Test message tampering detection

3. **Performance Testing**:
   - Measure computation times
   - Measure communication overhead
   - Measure energy consumption

4. **Interoperability Testing**:
   - Test between different implementations
   - Test cross-platform compatibility
   - Verify cryptographic operation consistency

### 6.6 Deployment Considerations

#### 6.6.1 Certificate/Key Management

- TA manages long-term keys and certificates
- Vehicles receive c and A_4 at registration
- UAVs receive A_2, A_3, b at registration
- RSUs receive A_1, b at registration

#### 6.6.2 Key Rotation

- Short-term keys (a_i): Per authentication session
- Vehicle long-term key (c): Annual rotation recommended
- TA master key (s): Multi-year with secure backup

#### 6.6.3 Revocation Mechanism

- TA maintains revocation list
- Revoked entities cannot register
- Existing sessions continue until termination
- New sessions with revoked entities fail

#### 6.6.4 Network Deployment

**Timing Synchronization**:
- All entities must have loosely synchronized clocks
- NTP (Network Time Protocol) recommended
- Tolerance: ±5 seconds (configurable)

**Bandwidth Requirements**:
- Initial registration: One-time ~500 bytes per entity
- Per authentication: 3488 bits (436 bytes) total
- Minimal compared to typical IoV traffic

**Latency Requirements**:
- Acceptable latencies: < 1 second total
- Each hop (V→U, U→R, R→U, U→V): < 250 ms
- Adjustable based on network conditions

---

## Conclusion

UMAPE (UAV-Assisted Mutual Authentication Protocol using Edge-Computing) provides:

### Security Achievements
✓ 11/11 security properties guaranteed
✓ Formal proof via RO model
✓ Tool-verified via Scyther
✓ Resistant to 11 attack types
✓ Perfect forward secrecy

### Performance Achievements
✓ 45.80% computation reduction
✓ 45.05% energy reduction
✓ Minimal communication overhead (3488 bits)
✓ Practical storage requirements (1440 bits total)

### Practical Benefits
✓ Lightweight ECC-based design suitable for resource-constrained devices
✓ UAV-assisted coverage enables flexible IoV deployment
✓ Edge computing via RSUs reduces centralized load
✓ Scalable to large IoV systems

### Key Innovation
Integration of UAVs as authentication intermediaries combined with edge computing (RSUs) creates a distributed, flexible, and secure authentication infrastructure for modern IoV systems.

---

## References

[Complete list of 33 references from the paper - See original paper for full citations]

**Note**: This document extracted from IEEE paper "UMAPE: A UAV-Assisted Secure Mutual Authentication Protocol using Edge-Computing for Enhanced IoV Systems" by Ghosh, Das, and Bagchi (2025)
