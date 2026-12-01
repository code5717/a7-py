#!/usr/bin/env bash

set -u

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

export PYTHONPATH="$ROOT_DIR${PYTHONPATH:+:$PYTHONPATH}"

TOTAL_CHECKS=0
FAILED_CHECKS=0
SKIPPED_CHECKS=0

# Kill switch: per-check timeout plus check selection.
# A7_CHECK_TIMEOUT (seconds, default 3600, 0 disables) bounds each check so a
# hung suite fails fast instead of hanging the gate. --timeout SECS overrides
# it. --only SUB (repeatable) runs only matching checks. --skip SUB
# (repeatable) skips matching checks. Match is a case-insensitive substring
# of the check title. --no-zig and --fast skip Zig toolchain checks locally.
CHECK_TIMEOUT="${A7_CHECK_TIMEOUT:-3600}"
PYTEST_WORKERS="${A7_PYTEST_WORKERS-8}"
NO_ZIG=0
FAST_MODE=0
ONLY_FILTERS=()
SKIP_FILTERS=()

usage() {
    echo "Usage: $0 [--timeout SECS] [--no-zig] [--fast] [--only SUB]... [--skip SUB]..."
    echo "  --no-zig            Skip Zig toolchain checks and run pytest -m 'not zig'."
    echo "  --fast              Skip Zig toolchain checks and run pytest -m 'not zig and not slow'."
    echo "  A7_CHECK_TIMEOUT env sets the default per-check timeout (0 disables)."
    echo "  A7_PYTEST_WORKERS env sets pytest workers (1..8, default 8)."
}

# Every flag that takes a value fails loudly without one, and an unknown
# argument is an error: a typo must not turn into a green run.
need_value() {
    if (( $# < 2 )); then
        echo "error: $1 needs a value" >&2
        usage >&2
        exit 2
    fi
}

while (( $# > 0 )); do
    case "$1" in
        --timeout=*) CHECK_TIMEOUT="${1#--timeout=}"; shift ;;
        --timeout)   need_value "$@"; CHECK_TIMEOUT="$2"; shift 2 ;;
        --no-zig)    NO_ZIG=1; shift ;;
        --fast)      FAST_MODE=1; NO_ZIG=1; shift ;;
        --only=*)    ONLY_FILTERS+=("${1#--only=}"); shift ;;
        --only)      need_value "$@"; ONLY_FILTERS+=("$2"); shift 2 ;;
        --skip=*)    SKIP_FILTERS+=("${1#--skip=}"); shift ;;
        --skip)      need_value "$@"; SKIP_FILTERS+=("$2"); shift 2 ;;
        --help|-h)   usage; exit 0 ;;
        *)
            echo "error: unknown argument: $1" >&2
            usage >&2
            exit 2
            ;;
    esac
done

if ! [[ "$CHECK_TIMEOUT" =~ ^[0-9]+$ ]]; then
    echo "error: timeout must be a whole number of seconds, got '$CHECK_TIMEOUT'" >&2
    exit 2
fi

if ! [[ "$PYTEST_WORKERS" =~ ^[1-8]$ ]]; then
    echo "error: A7_PYTEST_WORKERS must be an integer from 1 to 8, got '$PYTEST_WORKERS'" >&2
    exit 2
fi

MANAGED_ZIG_CACHE=""
cleanup() {
    if [[ -n "$MANAGED_ZIG_CACHE" && -d "$MANAGED_ZIG_CACHE" ]]; then
        rm -rf "$MANAGED_ZIG_CACHE"
    fi
}
trap cleanup EXIT

if [[ -z "${A7_ZIG_CACHE_DIR:-}" && -z "${A7_TEST_ZIG_CACHE:-}" ]]; then
    MANAGED_ZIG_CACHE="$(mktemp -d "${TMPDIR:-/tmp}/a7-gate-zig-cache-XXXXXX")"
    mkdir -p "$MANAGED_ZIG_CACHE/local" "$MANAGED_ZIG_CACHE/global"
    export A7_ZIG_CACHE_DIR="$MANAGED_ZIG_CACHE"
    export A7_TEST_ZIG_CACHE="$MANAGED_ZIG_CACHE"
elif [[ -z "${A7_ZIG_CACHE_DIR:-}" ]]; then
    export A7_ZIG_CACHE_DIR="$A7_TEST_ZIG_CACHE"
elif [[ -z "${A7_TEST_ZIG_CACHE:-}" ]]; then
    export A7_TEST_ZIG_CACHE="$A7_ZIG_CACHE_DIR"
fi

should_run() {
    local title="$1"
    local lower
    lower="$(printf '%s' "$title" | tr '[:upper:]' '[:lower:]')"
    local f
    if (( ${#ONLY_FILTERS[@]} > 0 )); then
        local hit=0
        for f in "${ONLY_FILTERS[@]}"; do
            case "$lower" in
                *"$(printf '%s' "$f" | tr '[:upper:]' '[:lower:]')"*) hit=1; break ;;
            esac
        done
        (( hit == 0 )) && return 1
    fi
    for f in "${SKIP_FILTERS[@]}"; do
        case "$lower" in
            *"$(printf '%s' "$f" | tr '[:upper:]' '[:lower:]')"*) return 1 ;;
        esac
    done
    return 0
}

run_check() {
    local title="$1"
    shift

    if ! should_run "$title"; then
        SKIPPED_CHECKS=$((SKIPPED_CHECKS + 1))
        echo "$title"
        printf 'SKIP: filter\n\n'
        return 0
    fi

    TOTAL_CHECKS=$((TOTAL_CHECKS + 1))
    echo "$title"

    local started="$SECONDS"
    local output
    local status
    if (( CHECK_TIMEOUT > 0 )) && command -v timeout >/dev/null 2>&1; then
        output="$(timeout --signal=TERM --kill-after=60 "$CHECK_TIMEOUT" "$@" 2>&1)"
        status=$?
        if (( status == 124 )); then
            local timed_out_s=$((SECONDS - started))
            printf 'FAIL (%ss): TIMEOUT after %ss (A7_CHECK_TIMEOUT/--timeout kill switch)\n\n' \
                "$timed_out_s" "$CHECK_TIMEOUT"
            FAILED_CHECKS=$((FAILED_CHECKS + 1))
            return 0
        fi
    else
        output="$("$@" 2>&1)"
        status=$?
    fi

    local elapsed=$((SECONDS - started))
    local summary
    summary="$(printf '%s\n' "$output" | tail -n 1)"
    if [[ -z "$summary" ]]; then
        summary="(no output)"
    fi

    if (( status == 0 )); then
        printf 'PASS (%ss): %s\n\n' "$elapsed" "$summary"
        return 0
    fi

    local fail_log
    fail_log="$(mktemp "${TMPDIR:-/tmp}/a7-gate-fail-XXXXXX.log")"
    printf '%s\n' "$output" > "$fail_log"

    printf 'FAIL (%ss): %s\n' "$elapsed" "$summary"
    echo "---- recent output (full log: $fail_log) ----"
    printf '%s\n' "$output" | tail -n 40
    echo "---------------------------------------------"
    echo ""
    FAILED_CHECKS=$((FAILED_CHECKS + 1))
    return 0
}

run_zig_check() {
    local title="$1"
    shift

    if (( NO_ZIG == 1 )); then
        local reason="--no-zig"
        if (( FAST_MODE == 1 )); then
            reason="--fast"
        fi
        SKIPPED_CHECKS=$((SKIPPED_CHECKS + 1))
        echo "$title"
        printf 'SKIP: %s\n\n' "$reason"
        return 0
    fi

    run_check "$title" "$@"
}

GATE_START="$SECONDS"

echo "============================================================"
echo "A7 COMPILER - COMPLETE TEST RESULTS"
echo "============================================================"
echo ""

run_check "Release Version Check:" \
    uv run python scripts/verify_release_version.py

run_check "Mutation Target Freshness Check:" \
    uv run python scripts/mutation_harness.py --validate

run_check "Source Compile Check (examples and modules):" \
    uv run python scripts/verify_sources_check.py

PYTEST_ARGS=(uv run pytest --tb=short -q -n "$PYTEST_WORKERS")
if (( FAST_MODE == 1 )); then
    PYTEST_ARGS+=(-m "not zig and not slow")
elif (( NO_ZIG == 1 )); then
    PYTEST_ARGS+=(-m "not zig")
fi

run_check "All Pytest Tests:" \
    "${PYTEST_ARGS[@]}"

run_zig_check "Examples E2E Verification (compile/build/run/output):" \
    uv run python scripts/verify_examples_e2e.py

run_zig_check "Debug Artifact Build Verification (Zig):" \
    uv run python scripts/build_examples.py --profile debug --backend zig --clean

run_zig_check "Release Artifact Build Verification (Zig):" \
    uv run python scripts/build_examples.py --profile release --backend zig --clean

run_zig_check "Fast Artifact Build Verification (Zig):" \
    uv run python scripts/build_examples.py --profile fast --backend zig --clean

run_zig_check "Bench Perf (timing ratios report-only):" \
    uv run python scripts/bench_perf.py

run_check "Error Stage Verification (mode/format matrix):" \
    uv run python scripts/verify_error_stages.py --mode-set all --format both

run_check "Docs Style Check:" \
    uv run python scripts/check_docs_style.py

run_check "Secrets Check:" \
    uv run python scripts/check_no_secrets.py

run_check "Package Build:" \
    bash -lc 'rm -rf dist && uv build'

run_zig_check "Wheel and Source Distribution Native Verification:" \
    uv run python scripts/verify_wheel_install.py --skip-build --verify-sdist

PASSED_CHECKS=$((TOTAL_CHECKS - FAILED_CHECKS))
TOTAL_ELAPSED=$((SECONDS - GATE_START))
echo "============================================================"
echo "Summary: ${PASSED_CHECKS}/${TOTAL_CHECKS} checks passed (${SKIPPED_CHECKS} skipped, ${TOTAL_ELAPSED}s, timeout ${CHECK_TIMEOUT}s, 124 means kill switch fired)"

if (( TOTAL_CHECKS == 0 )); then
    echo "error: no check ran; --only/--skip matched nothing to run" >&2
    exit 2
fi

if (( FAILED_CHECKS > 0 )); then
    exit 1
fi
