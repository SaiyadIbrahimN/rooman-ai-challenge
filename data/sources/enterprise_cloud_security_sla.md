# Enterprise Cloud Security and Service Level Agreement (SLA) Matrix

## Service Availability Tiers
The Service Provider maintains four enterprise SLA tiers governing platform uptime, disaster recovery parameters, and financial service credits:

| Tier Level | Monthly Uptime Commitment | Max Allowed Monthly Downtime | Recovery Point Objective (RPO) | Recovery Time Objective (RTO) |
| :--- | :--- | :--- | :--- | :--- |
| **Bronze** | 99.0% | 7.20 hours | 24 hours | 12 hours |
| **Silver** | 99.5% | 3.65 hours | 6 hours | 4 hours |
| **Gold** | 99.95% | 21.9 minutes | 15 minutes | 1 hour |
| **Platinum Mission-Critical** | 99.999% ("Five Nines") | 26.3 seconds | 0 seconds (Synchronous Multi-Region) | 5 minutes |

## Financial Penalty and Service Credit Schedule
If monthly availability drops below the committed tier threshold, customer accounts are credited according to the following matrix:
- **Uptime 99.90% to 99.94% (Gold Tier Breach)**: 10% monthly subscription credit.
- **Uptime 99.00% to 99.89%**: 25% monthly subscription credit.
- **Uptime below 99.00%**: 50% monthly subscription credit plus right to immediate contract termination without penalty.
- **Credit Claim Window**: Customers must submit a claim in writing within thirty (30) calendar days of the month during which the breach occurred.

## Compliance and Security Certifications
- **SOC-2 Type II**: Annual audits conducted under AICPA trust services criteria covering Security, Confidentiality, and Availability.
- **HIPAA and HITECH Compliance**: Business Associate Agreements (BAAs) executed for all Gold and Platinum tier healthcare customers with AES-256 at-rest and TLS 1.3 in-transit encryption.
- **ISO/IEC 27001:2022**: Full information security management system (ISMS) certification across all North American and European datacenter clusters.
