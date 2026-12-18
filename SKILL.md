---
name: sql-mysql-innodb-performance
description: >-
  Use when: MySQL CPU, disk I/O, or lock-wait latency spikes under OLTP load. Tunes MySQL 8.0+ InnoDB workloads by sizing the buffer pool, optimizing clustered primary keys, and diagnosing gap-lock and redo-log bottlenecks. Produces: Tuned my.cnf / parameter group diff (buffer pool, redo log, flush, isolation). | Kích hoạt khi cần: Tối ưu Hiệu năng MySQL InnoDB Buffer Pool, Chỉ mục và Khóa - Tinh chỉnh tải MySQL 8.0+ InnoDB bằng cách định cỡ buffer pool, tối ưu khóa chính clustered và chẩn đoán nghẽn gap-lock cùng redo-log..
---

# MySQL InnoDB Buffer Pool, Index, and Lock Contention Tuning (Tối ưu Hiệu năng MySQL InnoDB Buffer Pool, Chỉ mục và Khóa)

> **Language Rule / Quy tắc ngôn ngữ:** Respond in the user's language (English or Vietnamese) or bilingually when requested.
> **Category / Danh mục:** Database & SQL Engineering | **Repository:** `vbc-official/sql-mysql-innodb-performance`
> **VI Summary:** Tinh chỉnh tải MySQL 8.0+ InnoDB bằng cách định cỡ buffer pool, tối ưu khóa chính clustered và chẩn đoán nghẽn gap-lock cùng redo-log.

## 1. When to Use / Khi nào kích hoạt
- MySQL CPU, disk I/O, or lock-wait latency spikes under OLTP load.
- Migrating or scaling InnoDB tables with large secondary indexes or high-concurrency writes.
- Investigating InnoDB deadlocks caused by gap locks or next-key locks.

## 2. Core Principles & Standards / Nguyên tắc & Tiêu chuẩn
- InnoDB tables are physically clustered by the PRIMARY KEY; every secondary index stores the primary key as its row pointer.
- Keep the working set of hot data and indexes inside innodb_buffer_pool_size (typically 60-75% of dedicated DB RAM).
- Understand InnoDB's default REPEATABLE READ next-key locking, which locks index gaps and can cause unexpected deadlocks on range or missing-row queries.

## 3. Required Inputs / Dữ liệu đầu vào
| Input Field | Requirement & Format |
| :--- | :--- |
| **MySQL Version & Config** | Output of SHOW VARIABLES LIKE 'innodb_%' and transaction_isolation. |
| **InnoDB Status & Metrics** | SHOW ENGINE INNODB STATUS and performance_schema lock/wait summaries. |
| **Schema & Primary Keys** | SHOW CREATE TABLE for hot tables including PK types and secondary indexes. |
| **Host Resources** | Total RAM, vCPU, and NVMe/SSD IOPS capacity. |

## 4. Step-by-Step Workflow / Quy trình thực hiện
### Step 1: Audit Clustered Primary Keys and Secondary Index Overhead
  - Verify every InnoDB table has an explicit, narrow, monotonically increasing PK (BIGINT AUTO_INCREMENT or ordered UUID) to avoid page splits and bloated secondary indexes.
  - Check for redundant indexes using sys.schema_redundant_indexes.

### Step 2: Size Buffer Pool and Redo Log Capacity
  - Set innodb_buffer_pool_size to 60-75% of RAM on dedicated database hosts and verify buffer pool hit ratio > 99%.
  - Size innodb_redo_log_capacity (MySQL 8.0.30+) to hold 1-2 hours of peak write traffic so checkpointing remains smooth.

### Step 3: Inspect Slow Queries and Execution Plans
  - Enable slow_query_log with long_query_time = 0.2 and analyze with EXPLAIN ANALYZE (MySQL 8.0.18+).
  - Eliminate Using temporary; Using filesort on hot queries by adding covering composite indexes.

### Step 4: Diagnose Gap-Lock and Metadata-Lock Contention
  - Inspect LATEST DETECTED DEADLOCK in SHOW ENGINE INNODB STATUS and performance_schema.data_locks.
  - Consider READ COMMITTED if the application does not require snapshot-consistent reads across statements, eliminating most gap locks.

### Step 5: Validate Online DDL Safety
  - Use ALGORITHM=INSTANT or ALGORITHM=INPLACE, LOCK=NONE where supported by MySQL 8.0+.
  - Use pt-online-schema-change or gh-ost for table-rebuilding alterations on large tables.

## 5. Rules, Formulas & Guardrails / Quy tắc kiểm soát
- Clustered Index Rule: Secondary index entry size = secondary key columns + full PRIMARY KEY bytes.
- Buffer Pool Hit Ratio: (1 - Innodb_buffer_pool_reads / Innodb_buffer_pool_read_requests) * 100 should exceed 99% for OLTP.
- Flush Setting: Keep innodb_flush_log_at_trx_commit = 1 and sync_binlog = 1 for full ACID durability; only relax for disposable data.

## 6. Common Pitfalls & Verification Checklist / Lỗi thường gặp & Checklist nghiệm thu
### Common Pitfalls to Avoid
- [!] Using a 36-byte VARCHAR(36) random UUIDv4 as an InnoDB PRIMARY KEY, fragmenting the clustered index and bloating every secondary index.
- [!] Forgetting that INSERT ... ON DUPLICATE KEY UPDATE and range UPDATEs under REPEATABLE READ acquire gap locks that frequently deadlock.
- [!] Sizing innodb_buffer_pool_size > 80% of RAM, leaving too little memory for per-connection sort/join buffers and causing OOM kills.

### Verification Checklist
- [ ] Tuned my.cnf / parameter group diff (buffer pool, redo log, flush, isolation).
- [ ] Clustered PK and secondary index optimization DDL.
- [ ] Deadlock root-cause analysis from INNODB STATUS / data_locks.
- [ ] Online DDL execution plan (INSTANT/INPLACE or gh-ost).
