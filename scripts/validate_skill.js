#!/usr/bin/env node
"use strict";

const fs = require("fs");
const path = require("path");

const SKILL_SPEC = {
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
};

function buildTemplate() {
  const tpl = {};
  for (const item of SKILL_SPEC.inputsRequired) {
    tpl[item.field] = "";
  }
  return tpl;
}

function validateInput(payload) {
  const present = [];
  const missing = [];
  for (const item of SKILL_SPEC.inputsRequired) {
    const val = payload[item.field];
    if (val === undefined || val === null || String(val).trim() === "") missing.push(item.field);
    else present.push(item.field);
  }
  const total = SKILL_SPEC.inputsRequired.length;
  const score = total > 0 ? Math.round((present.length / total) * 1000) / 10 : 100;
  return { slug: SKILL_SPEC.slug, ready: missing.length === 0, readinessPercent: score, presentFields: present, missingFields: missing };
}

function main() {
  const args = process.argv.slice(2);
  const tplIdx = args.indexOf("--template");
  if (tplIdx !== -1 && args[tplIdx + 1]) {
    const target = path.resolve(args[tplIdx + 1]);
    fs.writeFileSync(target, JSON.stringify(buildTemplate(), null, 2) + "\n", "utf8");
    console.log("Created template:", target);
    return;
  }
  const valIdx = args.indexOf("--validate");
  if (valIdx !== -1 && args[valIdx + 1]) {
    const result = validateInput(JSON.parse(fs.readFileSync(path.resolve(args[valIdx + 1]), "utf8")));
    console.log(JSON.stringify(result, null, 2));
    if (!result.ready) process.exitCode = 2;
    return;
  }
  if (args.includes("--checklist")) {
    SKILL_SPEC.checklist.forEach((item, i) => console.log(`${i + 1}. [ ] ${item}`));
    return;
  }
  console.log(JSON.stringify({
    id: SKILL_SPEC.id,
    slug: SKILL_SPEC.slug,
    title: SKILL_SPEC.title,
    category: SKILL_SPEC.category,
    requiredFields: SKILL_SPEC.inputsRequired.map((x) => x.field),
  }, null, 2));
}

if (require.main === module) {
  main();
}

module.exports = { SKILL_SPEC, buildTemplate, validateInput };
