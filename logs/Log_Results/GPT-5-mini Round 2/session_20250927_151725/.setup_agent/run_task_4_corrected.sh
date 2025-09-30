#!/usr/bin/env bash
# Run corrected Gradle module test task with resource constraints and capture logs for inspection
LOG_DIR=/workspace/.setup_agent/logs
LOG_FILE="$LOG_DIR/task_4_gradle_test.log"
INSPECT_SCRIPT=/workspace/.setup_agent/inspect_task_4_nops_subst.sh
mkdir -p "$LOG_DIR"
cd /workspace/samza || { echo "Could not cd to /workspace/samza" > "$LOG_FILE"; exit 0; }
# Ensure wrapper is executable
if [ -f ./gradlew ]; then
  chmod +x ./gradlew || true
fi
# Conservative JVM args to reduce OOM risk
export GRADLE_OPTS='-Xmx2g -Xms512m'
# Run gradle wrapper for the corrected module tests; capture output
./gradlew --no-daemon clean :samza-test_2.12:test --stacktrace --info --max-workers=1 > "$LOG_FILE" 2>&1
EXIT_CODE=$?
# Append explicit exit marker for the inspector
echo "EXIT_CODE:$EXIT_CODE" >> "$LOG_FILE"
# Run the inspection script to produce summary files
if [ -x "$INSPECT_SCRIPT" ]; then
  /usr/bin/env bash "$INSPECT_SCRIPT"
else
  echo "Inspect script missing or not executable: $INSPECT_SCRIPT" >> "$LOG_FILE"
fi
# Exit with zero so orchestration continues; results are in logs
exit 0
