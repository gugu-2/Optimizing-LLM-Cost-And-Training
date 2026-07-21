"""
Immutable Audit Log for Compliance (SOC2 / HIPAA).
Records all access to PHI/PII and admin actions.
"""
import logging
import json
import time

logger = logging.getLogger("cerberus.audit")

class AuditLog:
    def __init__(self, log_path: str = "audit.jsonl"):
        self.log_path = log_path

    def record_access(self, tenant_id: str, request_id: str, action: str, details: dict):
        """
        Record a compliance-relevant action.
        This must be immutable in a real system (e.g., AWS QLDB or append-only S3).
        """
        entry = {
            "timestamp": time.time(),
            "tenant_id": tenant_id,
            "request_id": request_id,
            "action": action,
            "details": details
        }
        
        # Log to dedicated audit stream
        logger.info(f"[AUDIT] {json.dumps(entry)}")
        
        # In a real system, we write to an append-only file/store here
        with open(self.log_path, "a") as f:
            f.write(json.dumps(entry) + "\n")

audit_log = AuditLog()
