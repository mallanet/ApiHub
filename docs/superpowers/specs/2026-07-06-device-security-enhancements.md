# Spec: Advanced Device Identity & Fingerprinting

## 1. Problem Statement
The current Gatekeeper relies solely on IP addresses. In environments with NAT (Network Address Translation) or shared public IPs, multiple users appear as a single IP, creating a security hole where one approval grants access to everyone on that network.

## 2. Proposed Solution: Device Fingerprinting
Instead of a simple IP check, we will implement a multi-factor identity system combining the network layer (IP) with the application layer (Browser Fingerprint).

### 2.1 How it works
We will generate a unique hash (the "Fingerprint") on the client side using a combination of browser attributes:
- User-Agent string
- Screen resolution and color depth
- Timezone and Language
- Installed fonts and plugins
- Canvas/WebGL rendering characteristics (unique to each GPU/Driver combo)

## 3. Technical Implementation

### 3.1 Frontend (The Collector)
Implement a small JavaScript utility (e.g., using `FingerprintJS`) that:
1. Generates a unique hash of the device.
2. Sends this hash in a custom HTTP header (e.g., `X-Device-Fingerprint`) with every request.

### 3.2 Backend (The Validator)
1. **Model Update**: Add a `device_fingerprint` field (CharField) to the `AccesoApi` model.
2. **Middleware Update**: 
   - The `GatekeeperMiddleware` will now extract both the IP and the `X-Device-Fingerprint` header.
   - A request is only granted if **both** the IP and the Fingerprint match an approved record.
   - If the IP matches but the Fingerprint is different, it's treated as a "New Device on known network" $ightarrow$ request new approval.

## 4. Security Benefits
- **Granularity**: Two people in the same office (same IP) will have different fingerprints.
- **Persistence**: Even if a user's IP changes (dynamic IP), the fingerprint remains the same, allowing for a smoother experience if we choose to trust the fingerprint over the IP.
- **Fraud Prevention**: Makes it significantly harder to spoof access by simply mimicking an IP.

## 5. Implementation Roadmap
1. [ ] Integrate FingerprintJS in the frontend.
2. [ ] Add `device_fingerprint` field to `AccesoApi` model via migration.
3. [ ] Update `GatekeeperMiddleware` to validate the fingerprint header.
4. [ ] Update Admin panel to show the fingerprint for better auditing.
