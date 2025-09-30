#!/usr/bin/env bash
set -euo pipefail
LOG_DIR=/workspace/.setup_agent/logs
LOG_FILE="$LOG_DIR/task_4_gradle_test.log"
TAIL_FILE="$LOG_DIR/task_4_gradle_test_tail.log"
SUMMARY_FILE="$LOG_DIR/task_4_summary.txt"
INSPECT_OUT="$LOG_DIR/task_4_inspect_output.txt"
XML_LIST="$LOG_DIR/task4_xml_list0.txt"
mkdir -p "$LOG_DIR"
{
  echo "=== Task 4 Test Inspection Summary ==="
  echo "Log file: $LOG_FILE"
  if [ ! -f "$LOG_FILE" ]; then
    echo "ERROR: Log file not found: $LOG_FILE"
    echo "ERROR: Log file not found: $LOG_FILE" > "$SUMMARY_FILE"
    exit 0
  fi

  # EXIT_CODE
  EXIT_CODE=$(grep '^EXIT_CODE:' "$LOG_FILE" | tail -n 1 | sed -n 's/^EXIT_CODE:\([0-9]*\).*/\1/p' || true)
  if [ -z "$EXIT_CODE" ]; then
    EXIT_CODE="unknown"
  fi
  echo "EXIT_CODE: $EXIT_CODE"

  # Build status
  BUILD_LINE=$(grep -E "BUILD (SUCCESS|FAILED)" -m1 "$LOG_FILE" || true)
  if [ -n "$BUILD_LINE" ]; then
    echo "BUILD_LINE: $BUILD_LINE"
  else
    echo "BUILD_LINE: not found"
  fi

  # Detect daemon crash / OOM / killed
  DAEMON_ISSUE=$(grep -Ei "Daemon disappeared|OutOfMemoryError|Killed|OOM|OutOfMemory" -m1 "$LOG_FILE" || true)
  if [ -n "$DAEMON_ISSUE" ]; then
    echo "DAEMON_ISSUE_DETECTED: $DAEMON_ISSUE"
  else
    echo "DAEMON_ISSUE_DETECTED: none"
  fi

  echo ""
  echo "--- Tail of log (last 300 lines) ---"
  if [ -f "$TAIL_FILE" ]; then
    tail -n 300 "$TAIL_FILE" || true
  else
    tail -n 300 "$LOG_FILE" || true
  fi
  echo ""

  # Locate TEST-*.xml files under /workspace/samza/build using find -print0 to a file
  echo "Searching for TEST-*.xml under /workspace/samza/build ..."
  rm -f "$XML_LIST"
  find /workspace/samza/build -type f -name 'TEST-*.xml' -print0 2>/dev/null > "$XML_LIST" || true

  TOTAL_TESTS=0
  TOTAL_FAILURES=0
  TOTAL_ERRORS=0
  TOTAL_SKIPPED=0
  XML_COUNT=0

  if [ -s "$XML_LIST" ]; then
    # read null-separated entries
    while IFS= read -r -d '' f; do
      XML_COUNT=$((XML_COUNT+1))
      t=$(sed -n 's/.*tests="\([0-9]*\)".*/\1/p' "$f" | head -n1 || true)
      fcount=$(sed -n 's/.*failures="\([0-9]*\)".*/\1/p' "$f" | head -n1 || true)
      e=$(sed -n 's/.*errors="\([0-9]*\)".*/\1/p' "$f" | head -n1 || true)
      s=$(sed -n 's/.*skipped="\([0-9]*\)".*/\1/p' "$f" | head -n1 || true)
      t=${t:-0}
      fcount=${fcount:-0}
      e=${e:-0}
      s=${s:-0}
      echo "  $f -> tests=$t failures=$fcount errors=$e skipped=$s"
      TOTAL_TESTS=$((TOTAL_TESTS + t))
      TOTAL_FAILURES=$((TOTAL_FAILURES + fcount))
      TOTAL_ERRORS=$((TOTAL_ERRORS + e))
      TOTAL_SKIPPED=$((TOTAL_SKIPPED + s))
    done < "$XML_LIST"
  else
    echo "TEST_XML_COUNT: 0"
  fi

  echo ""
  echo "Aggregated test totals: tests=$TOTAL_TESTS failures=$TOTAL_FAILURES errors=$TOTAL_ERRORS skipped=$TOTAL_SKIPPED"
  echo "Listing test report directories (build/reports/tests):"
  if [ -d /workspace/samza/build/reports/tests ]; then
    ls -R /workspace/samza/build/reports/tests 2>/dev/null || echo "No HTML/text test reports found under build/reports/tests"
  else
    echo "No HTML/text test reports found under build/reports/tests"
  fi

  # Write summary file
  {
    echo "EXIT_CODE: $EXIT_CODE"
    echo "BUILD_LINE: ${BUILD_LINE:-not found}"
    echo "DAEMON_ISSUE_DETECTED: ${DAEMON_ISSUE:-none}"
    echo "TEST_XML_COUNT: $XML_COUNT"
    echo "TOTAL_TESTS: $TOTAL_TESTS"
    echo "TOTAL_FAILURES: $TOTAL_FAILURES"
    echo "TOTAL_ERRORS: $TOTAL_ERRORS"
    echo "TOTAL_SKIPPED: $TOTAL_SKIPPED"
  } > "$SUMMARY_FILE"

} 2>&1 | tee "$INSPECT_OUT"

# Exit successfully
exit 0
