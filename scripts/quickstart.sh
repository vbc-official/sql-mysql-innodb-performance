#!/usr/bin/env bash
set -euo pipefail

SKILL_ID="062"
SKILL_SLUG="sql-mysql-innodb-performance"
REPO_URL="https://github.com/vbc-official/sql-mysql-innodb-performance.git"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

show_help() {
  cat <<EOF
Usage: bash scripts/quickstart.sh [--info | --inputs | --checklist | --template FILE | --validate FILE | --install DIR]
Skill: [${SKILL_ID}] ${SKILL_SLUG}
EOF
}

show_info() {
  printf 'Skill ID: %s\n' "${SKILL_ID}"
  printf 'Slug:     %s\n' "${SKILL_SLUG}"
  printf 'Repo:     %s\n' "${REPO_URL}"
}

show_inputs() {
  printf 'Required inputs for %s:\n' "${SKILL_SLUG}"
  printf '  - %s: %s\n' "MySQL Version & Config" "Output of SHOW VARIABLES LIKE 'innodb_%' and transaction_isolation."
  printf '  - %s: %s\n' "InnoDB Status & Metrics" "SHOW ENGINE INNODB STATUS and performance_schema lock/wait summaries."
  printf '  - %s: %s\n' "Schema & Primary Keys" "SHOW CREATE TABLE for hot tables including PK types and secondary indexes."
  printf '  - %s: %s\n' "Host Resources" "Total RAM, vCPU, and NVMe/SSD IOPS capacity."
}

show_checklist() {
  printf 'Verification checklist for %s:\n' "${SKILL_SLUG}"
  printf '%s\n' "1. [ ] Tuned my.cnf / parameter group diff (buffer pool, redo log, flush, isolation)."
  printf '%s\n' "2. [ ] Clustered PK and secondary index optimization DDL."
  printf '%s\n' "3. [ ] Deadlock root-cause analysis from INNODB STATUS / data_locks."
  printf '%s\n' "4. [ ] Online DDL execution plan (INSTANT/INPLACE or gh-ost)."
}

MODE="${1:---info}"
case "${MODE}" in
  --help|-h) show_help ;;
  --info) show_info ;;
  --inputs) show_inputs ;;
  --checklist) show_checklist ;;
  --template)
    OUT_FILE="${2:-input-template.json}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --template "${OUT_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --template "${OUT_FILE}"; fi
    ;;
  --validate)
    IN_FILE="${2:?Missing input JSON file path}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --validate "${IN_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --validate "${IN_FILE}"; fi
    ;;
  --install)
    TARGET_DIR="${2:-.agents/skills/${SKILL_SLUG}}"
    git clone "${REPO_URL}" "${TARGET_DIR}"
    ;;
  *)
    show_help
    exit 1
    ;;
esac
