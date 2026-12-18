#!/usr/bin/env python3
"""Python runner and input validator for sql-mysql-innodb-performance."""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

SKILL_SPEC: Dict[str, Any] = json.loads(r"""{
  "id": "062",
  "slug": "sql-mysql-innodb-performance",
  "title": "MySQL InnoDB Buffer Pool, Index, and Lock Contention Tuning",
  "description": "Tunes MySQL 8.0+ InnoDB workloads by sizing the buffer pool, optimizing clustered primary keys, and diagnosing gap-lock and redo-log bottlenecks.",
  "category": "Database & SQL Engineering",
  "language": "en",
  "nd30Compliant": false,
  "inputsRequired": [
    {
      "field": "MySQL Version & Config",
      "detail": "Output of SHOW VARIABLES LIKE 'innodb_%' and transaction_isolation."
    },
    {
      "field": "InnoDB Status & Metrics",
      "detail": "SHOW ENGINE INNODB STATUS and performance_schema lock/wait summaries."
    },
    {
      "field": "Schema & Primary Keys",
      "detail": "SHOW CREATE TABLE for hot tables including PK types and secondary indexes."
    },
    {
      "field": "Host Resources",
      "detail": "Total RAM, vCPU, and NVMe/SSD IOPS capacity."
    }
  ],
  "workflowSteps": [
    {
      "stepTitle": "Audit Clustered Primary Keys and Secondary Index Overhead",
      "actions": [
        "Verify every InnoDB table has an explicit, narrow, monotonically increasing PK (BIGINT AUTO_INCREMENT or ordered UUID) to avoid page splits and bloated secondary indexes.",
        "Check for redundant indexes using sys.schema_redundant_indexes."
      ]
    },
    {
      "stepTitle": "Size Buffer Pool and Redo Log Capacity",
      "actions": [
        "Set innodb_buffer_pool_size to 60-75% of RAM on dedicated database hosts and verify buffer pool hit ratio > 99%.",
        "Size innodb_redo_log_capacity (MySQL 8.0.30+) to hold 1-2 hours of peak write traffic so checkpointing remains smooth."
      ]
    },
    {
      "stepTitle": "Inspect Slow Queries and Execution Plans",
      "actions": [
        "Enable slow_query_log with long_query_time = 0.2 and analyze with EXPLAIN ANALYZE (MySQL 8.0.18+).",
        "Eliminate Using temporary; Using filesort on hot queries by adding covering composite indexes."
      ]
    },
    {
      "stepTitle": "Diagnose Gap-Lock and Metadata-Lock Contention",
      "actions": [
        "Inspect LATEST DETECTED DEADLOCK in SHOW ENGINE INNODB STATUS and performance_schema.data_locks.",
        "Consider READ COMMITTED if the application does not require snapshot-consistent reads across statements, eliminating most gap locks."
      ]
    },
    {
      "stepTitle": "Validate Online DDL Safety",
      "actions": [
        "Use ALGORITHM=INSTANT or ALGORITHM=INPLACE, LOCK=NONE where supported by MySQL 8.0+.",
        "Use pt-online-schema-change or gh-ost for table-rebuilding alterations on large tables."
      ]
    }
  ],
  "rules": [
    "Clustered Index Rule: Secondary index entry size = secondary key columns + full PRIMARY KEY bytes.",
    "Buffer Pool Hit Ratio: (1 - Innodb_buffer_pool_reads / Innodb_buffer_pool_read_requests) * 100 should exceed 99% for OLTP.",
    "Flush Setting: Keep innodb_flush_log_at_trx_commit = 1 and sync_binlog = 1 for full ACID durability; only relax for disposable data."
  ],
  "pitfalls": [
    "Using a 36-byte VARCHAR(36) random UUIDv4 as an InnoDB PRIMARY KEY, fragmenting the clustered index and bloating every secondary index.",
    "Forgetting that INSERT ... ON DUPLICATE KEY UPDATE and range UPDATEs under REPEATABLE READ acquire gap locks that frequently deadlock.",
    "Sizing innodb_buffer_pool_size > 80% of RAM, leaving too little memory for per-connection sort/join buffers and causing OOM kills."
  ],
  "checklist": [
    "Tuned my.cnf / parameter group diff (buffer pool, redo log, flush, isolation).",
    "Clustered PK and secondary index optimization DDL.",
    "Deadlock root-cause analysis from INNODB STATUS / data_locks.",
    "Online DDL execution plan (INSTANT/INPLACE or gh-ost)."
  ]
}""")


def build_template() -> Dict[str, str]:
    """Create starter JSON keyed by every required field."""
    return {item["field"]: "" for item in SKILL_SPEC["inputsRequired"]}


def validate_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Validate input JSON against required fields."""
    missing: List[str] = []
    present: List[str] = []
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        val = payload.get(field)
        if val is None or (isinstance(val, str) and not val.strip()):
            missing.append(field)
        else:
            present.append(field)
    total = len(SKILL_SPEC["inputsRequired"])
    score = round((len(present) / total) * 100, 1) if total else 100.0
    return {
        "skill": SKILL_SPEC["slug"],
        "ready": len(missing) == 0,
        "readinessPercent": score,
        "presentFields": present,
        "missingFields": missing,
    }


def render_runbook(payload: Dict[str, Any]) -> str:
    """Render structured Markdown runbook from supplied inputs."""
    lines = [
        f"# Runbook: [{SKILL_SPEC['id']}] {SKILL_SPEC['title']}",
        f"- Category: {SKILL_SPEC['category']}",
        "",
        "## Provided Inputs",
    ]
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        lines.append(f"- **{field}**: {payload.get(field, '<missing>')}")
    lines.append("")
    lines.append("## Workflow Steps")
    for idx, step in enumerate(SKILL_SPEC["workflowSteps"], start=1):
        lines.append(f"{idx}. **{step['stepTitle']}**")
        for act in step["actions"]:
            lines.append(f"   - {act}")
    lines.append("")
    lines.append("## Checklist")
    for chk in SKILL_SPEC["checklist"]:
        lines.append(f"- [ ] {chk}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=f"Runner for {SKILL_SPEC['slug']}")
    parser.add_argument("--info", action="store_true")
    parser.add_argument("--checklist", action="store_true")
    parser.add_argument("--template", metavar="FILE")
    parser.add_argument("--validate", metavar="FILE")
    parser.add_argument("--runbook", metavar="FILE")
    args = parser.parse_args()

    if args.template:
        out_path = Path(args.template)
        out_path.write_text(json.dumps(build_template(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote starter input template to {out_path}")
        return 0
    if args.validate:
        data = json.loads(Path(args.validate).read_text(encoding="utf-8"))
        report = validate_payload(data)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["ready"] else 2
    if args.runbook:
        data = json.loads(Path(args.runbook).read_text(encoding="utf-8"))
        print(render_runbook(data))
        return 0
    if args.checklist:
        for idx, chk in enumerate(SKILL_SPEC["checklist"], start=1):
            print(f"{idx}. [ ] {chk}")
        return 0

    print(json.dumps({
        "id": SKILL_SPEC["id"],
        "slug": SKILL_SPEC["slug"],
        "title": SKILL_SPEC["title"],
        "category": SKILL_SPEC["category"],
        "requiredInputCount": len(SKILL_SPEC["inputsRequired"]),
        "workflowStepCount": len(SKILL_SPEC["workflowSteps"]),
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
