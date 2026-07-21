"""
Compliance Gate.
Central entrypoint for checking if a tenant has compliance requirements enabled.
"""
from dataclasses import dataclass

@dataclass
class ComplianceSettings:
    hipaa_enabled: bool = False
    gdpr_enabled: bool = False
    soc2_audit_enabled: bool = False

class ComplianceGate:
    def __init__(self):
        self._configs: dict[str, ComplianceSettings] = {}

    def get_config(self, tenant_id: str) -> ComplianceSettings:
        # Default all to false for safety unless explicitly enabled
        return self._configs.get(tenant_id, ComplianceSettings())

    def enable_compliance(self, tenant_id: str, hipaa: bool, gdpr: bool, soc2: bool):
        self._configs[tenant_id] = ComplianceSettings(
            hipaa_enabled=hipaa,
            gdpr_enabled=gdpr,
            soc2_audit_enabled=soc2
        )

compliance_gate = ComplianceGate()
