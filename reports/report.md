# OWASP SAMM 2.0 — Maturity Assessment Report

- **Organization:** Acme FinTech (fictional)
- **Assessor:** Paschoal Diniz
- **Date:** 2026-07-20
- **Overall maturity:** **1.28 / 3.00**  `████░░░░░░`

## Maturity radar

![SAMM maturity radar](radar.svg)

_Solid = current maturity · dashed = target profile (0–3 scale)._

## Business function scores

| Business function | Score | |
|---|---|---|
| Governance | 1.04 | `███░░░░░░░` |
| Design | 1.21 | `████░░░░░░` |
| Implementation | 1.83 | `██████░░░░` |
| Verification | 1.33 | `████░░░░░░` |
| Operations | 1.00 | `███░░░░░░░` |

## Practice scores

| Code | Practice | Function | Current | Target | Gap |
|---|---|---|---|---|---|
| SM | Strategy & Metrics | Governance | 1.00 | 2.00 | +1.00 |
| PC | Policy & Compliance | Governance | 1.00 | 2.00 | +1.00 |
| EG | Education & Guidance | Governance | 1.12 | 1.50 | +0.38 |
| TA | Threat Assessment | Design | 1.38 | 2.00 | +0.62 |
| SR | Security Requirements | Design | 1.00 | 2.00 | +1.00 |
| SA | Security Architecture | Design | 1.25 | 2.00 | +0.75 |
| SB | Secure Build | Implementation | 2.12 | 3.00 | +0.88 |
| SD | Secure Deployment | Implementation | 1.88 | 3.00 | +1.12 |
| DM | Defect Management | Implementation | 1.50 | 2.00 | +0.50 |
| AA | Architecture Assessment | Verification | 1.00 | 2.00 | +1.00 |
| RT | Requirements-driven Testing | Verification | 1.25 | 2.00 | +0.75 |
| ST | Security Testing | Verification | 1.75 | 3.00 | +1.25 |
| IM | Incident Management | Operations | 1.00 | 2.00 | +1.00 |
| EM | Environment Management | Operations | 1.25 | 2.00 | +0.75 |
| OM | Operational Management | Operations | 0.75 | 1.50 | +0.75 |

## Improvement roadmap

15 practice(s) below target, ordered by gap (largest first):

### 1. ST · Security Testing (Verification) — gap +1.25
Current **1.75** → target **3.00**.

- **Stream A (Scalable Baseline) → Level 3:** Continuously tune automated security testing.
- **Stream B (Deep Understanding) → Level 2:** Standardize deep manual assessment.

### 2. SD · Secure Deployment (Implementation) — gap +1.12
Current **1.88** → target **3.00**.

- **Stream A (Deployment Process) → Level 2:** Automate deployment with security gates.
- **Stream B (Secret Management) → Level 3:** Automate secret rotation and auditing.

### 3. SM · Strategy & Metrics (Governance) — gap +1.00
Current **1.00** → target **2.00**.

- **Stream A (Create and Promote) → Level 2:** Publish a unified strategic roadmap aligned to business risk.
- **Stream B (Measure and Improve) → Level 1:** Define a basic set of security metrics.

### 4. PC · Policy & Compliance (Governance) — gap +1.00
Current **1.00** → target **2.00**.

- **Stream A (Policy and Standards) → Level 2:** Map policies to a framework and make them testable.
- **Stream B (Compliance Management) → Level 1:** Identify applicable external compliance obligations.

### 5. SR · Security Requirements (Design) — gap +1.00
Current **1.00** → target **2.00**.

- **Stream A (Software Requirements) → Level 2:** Standardize and reuse security requirements.
- **Stream B (Supplier Security) → Level 1:** Identify security expectations for suppliers.

### 6. AA · Architecture Assessment (Verification) — gap +1.00
Current **1.00** → target **2.00**.

- **Stream A (Architecture Validation) → Level 2:** Systematically validate the security architecture.
- **Stream B (Architecture Mitigation) → Level 1:** Identify architecture-level mitigations.

### 7. IM · Incident Management (Operations) — gap +1.00
Current **1.00** → target **2.00**.

- **Stream A (Incident Detection) → Level 2:** Standardize detection with defined triggers.
- **Stream B (Incident Response) → Level 1:** Define a basic incident response process.

### 8. SB · Secure Build (Implementation) — gap +0.88
Current **2.12** → target **3.00**.

- **Stream A (Build Process) → Level 3:** Enforce a fully automated, hardened build pipeline.
- **Stream B (Software Dependencies) → Level 3:** Continuously manage and remediate dependency risk.

### 9. SA · Security Architecture (Design) — gap +0.75
Current **1.25** → target **2.00**.

- **Stream A (Architecture Design) → Level 2:** Provide reference architectures and patterns.
- **Stream B (Technology Management) → Level 2:** Manage a standard secure technology baseline.

### 10. RT · Requirements-driven Testing (Verification) — gap +0.75
Current **1.25** → target **2.00**.

- **Stream A (Control Verification) → Level 2:** Derive test cases from security requirements.
- **Stream B (Misuse/Abuse Testing) → Level 2:** Standardize misuse/abuse testing.

### 11. EM · Environment Management (Operations) — gap +0.75
Current **1.25** → target **2.00**.

- **Stream A (Configuration Hardening) → Level 2:** Standardize hardening across environments.
- **Stream B (Patching and Updating) → Level 2:** Standardize a patch management process.

### 12. OM · Operational Management (Operations) — gap +0.75
Current **0.75** → target **1.50**.

- **Stream A (Data Protection) → Level 2:** Standardize data protection controls.
- **Stream B (Legacy Management) → Level 1:** Track system and end-of-life status.

### 13. TA · Threat Assessment (Design) — gap +0.62
Current **1.38** → target **2.00**.

- **Stream A (Application Risk Profile) → Level 2:** Standardize risk profiling across the portfolio.
- **Stream B (Threat Modeling) → Level 2:** Standardize a threat modeling methodology.

### 14. DM · Defect Management (Implementation) — gap +0.50
Current **1.50** → target **2.00**.

- **Stream A (Defect Tracking) → Level 2:** Standardize severity ratings and SLAs.
- **Stream B (Metrics and Feedback) → Level 2:** Analyze defect trends and feedback.

### 15. EG · Education & Guidance (Governance) — gap +0.38
Current **1.12** → target **1.50**.

- **Stream B (Organization and Culture) → Level 1:** Identify security champions informally.

---
_Generated by owasp-samm-toolkit. Model summarised from OWASP SAMM v2 (CC BY-SA 4.0) — see NOTICE._
