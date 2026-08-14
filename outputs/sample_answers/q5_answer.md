# Benchmark Question Q5

**Category**: Single-Source Policy  
**Question**: What are the RPO and RTO guarantees for the Platinum Mission-Critical tier in the cloud SLA matrix?  

## Synthesized Output

### Executive Summary

Based on verified passages from the indexed corpus, here are the findings for: *"What are the RPO and RTO guarantees for the Platinum Mission-Critical tier in the cloud SLA matrix?"*

### Synthesized Findings

- Service Availability Tiers The Service Provider maintains four enterprise SLA tiers governing platform uptime, disaster recovery parameters, and financial service credits: | Tier Level | Monthly Uptime Commitment | Max Allowed Monthly Downtime | Recovery Point Objective (RPO) | Recovery Time Objective (RTO) | | :--- | :--- | :--- | :--- | :--- | | **Bronze** | 99.0% | 7.20 hours | 24 hours | 12 hours | | **Silver** | 99.5% | 3.65 hours | 6 hours | 4 hours | | **Gold** | 99.95% | 21.9 minutes | 15 minutes | 1 hour | | **Platinum Mission-Critical** | 99.999% ("Five Nines") | 26.3 seconds | 0 seconds (Synchronous Multi-Region) | 5 minutes | [Doc: enterprise_cloud_security_sla.md, §2]

- - **Uptime 99.00% to 99.89%**: 25% monthly subscription credit. [Doc: enterprise_cloud_security_sla.md, §3]

- - **Uptime below 99.00%**: 50% monthly subscription credit plus right to immediate contract termination without penalty. [Doc: enterprise_cloud_security_sla.md, §3]

- - **Credit Claim Window**: Customers must submit a claim in writing within thirty (30) calendar days of the month during which the breach occurred. [Doc: enterprise_cloud_security_sla.md, §3]

- Enterprise Cloud Security and Service Level Agreement (SLA) Matrix Service Availability Tiers The Service Provider maintains four enterprise SLA tiers governing platform uptime, disaster recovery parameters, and financial service credits: [Doc: enterprise_cloud_security_sla.md, §1]

### Sources Cited
- **enterprise_cloud_security_sla.md** (§1) — *Enterprise Cloud Security Sla*
- **enterprise_cloud_security_sla.md** (§2) — *Enterprise Cloud Security Sla*
- **enterprise_cloud_security_sla.md** (§3) — *Enterprise Cloud Security Sla*
- **enterprise_cloud_security_sla.md** (§4) — *Enterprise Cloud Security Sla*

## Verification Details

- **Citation Coverage**: 100.0%
- **Faithfulness Score**: 100.0%
- **Execution Latency**: 0.005s
