"""Shared report validation for simulated, read-only evidence."""
from engine import ValidationError


def verify(data, tools, scenario):
    evidence = data.get("evidence", {})
    findings = data.get("findings", [])
    if not evidence:
        raise ValidationError("No evidence available for verification")
    for finding in findings:
        refs = finding.get("evidence_ids", [])
        if not refs or any(ref not in evidence for ref in refs):
            raise ValidationError("A finding references missing evidence")
    data["report"] = {"summary": f"{len(findings)} candidate finding(s) for review",
                      "findings": findings, "review_required": True}
    data["validated"] = True

