#!/bin/zsh
# brd-stemfit-lufs's chain (Phase A, the score cell SFL; ledger `board` `phase_board_stemfit_lufs`). One stage, `cell`;
# it self-gates: a failed step leaves STOPPED.json under the root (the step's own coded stop sits in cell/stop.json)
# and nothing later starts. board_dyn_chain.zsh's form, with the review's amendment A8 added.
#
#   (zero renders, before the launch, at the frozen commit:)
#   $MAIN -m learn.board_stemfit_check rows --data-dir D; $MAIN -m learn.board_stemfit_check plan --data-dir D
#   (then seal phase_board_stemfit_lufs_plan: plan.json's and rows.json's sha256, committed and pushed to origin/board)
#   zsh learn/board_stemfit_chain.zsh cell [--data D] [--root R] [--pids FILE]
#
# The cell stage: repro (A6, 4 renders), the first two searches alone, the three search shards, one rerun pass, the
# scores in three shards, the outcome (SFL, outcome.json), then cell.DONE. Every search and score step holds a render
# slot itself (at most 3 render processes on the machine) and waits while a separation runs.
#
# A8, before each launch of a rendering step: `pgrep -fl` for the render processes running on the machine (render
# servers and learn's python steps), written to the log, and the free disk checked against the 15 GB guard (below it,
# the chain stops before the launch; nothing is deleted). The chain never touches the PACE licence daemon, kills
# nothing, deletes nothing, and the worktree it runs from must not be removed or switched while it runs.
#
# Launch: zsh -c 'setopt no_bg_nice; nohup zsh learn/board_stemfit_chain.zsh cell --data ~/ndsp-presets > LOG 2>&1 &'.
# The chain keeps the Mac awake itself (caffeinate -w on its own pid) and never puts caffeinate in front of a python.
# PIDs: the chain's own, its caffeinate's and every python step's go to the PID file (--pids; default
# <data>/handover/<date>/stemfit-lufs-pids.txt); every step runs in the background and is waited on. When a shard
# fails, the chain stops without killing its sibling shards: STOPPED.json names the ones still running, and only those
# recorded PIDs may be killed.
#
# Test hooks (tests/test_board_stemfit_chain.py): CHAIN_FAKE=1 runs `true` in place of every step (printing it),
# CHAIN_FAIL=<step name> makes that step fail, CHAIN_SLOW=<seconds> makes every other dry step sleep that long, and
# CHAIN_FREE_GB=<n> stands in for the measured free disk.

setopt no_bg_nice pipe_fail no_unset

STAGE="${1:-}"
shift || true
DATA="${HOME}/ndsp-presets"
ROOT=""
PIDS=""
while (( $# > 0 )); do
  case "$1" in
    --data) DATA="$2"; shift 2 ;;
    --root) ROOT="$2"; shift 2 ;;
    --pids) PIDS="$2"; shift 2 ;;
    *) print -u2 "unknown argument: $1"; exit 64 ;;
  esac
done
[[ -n "${ROOT}" ]] || ROOT="${DATA}/board-stemfit"
[[ -n "${PIDS}" ]] || PIDS="${DATA}/handover/$(date '+%Y-%m-%d')/stemfit-lufs-pids.txt"
REPO="${0:A:h:h}"
MAIN="${CHAIN_MAIN:-${HOME}/projects/neuraldsp-preset-generator/.venv/bin/python}"
GUARD_GB=15
LOGS="${ROOT}/logs"
mkdir -p "${ROOT}" "${LOGS}" "${PIDS:h}"
cd "${REPO}" || exit 70

say() { print -r -- "$(date '+%Y-%m-%d %H:%M:%S') [${STAGE}] $*"; }

record() {       # record PID NAME: one line in the PID file
  print -r -- "$1 $2 (stage ${STAGE}, root ${ROOT}) $(date '+%Y-%m-%d %H:%M:%S')" >> "${PIDS}"
}

chain_stop() {   # chain_stop STEP RC [RUNNING_PIDS...]: the chain's own STOPPED.json; running siblings named, not killed
  local step="$1" rc="$2"
  shift 2
  local running="${(j:, :)@}"
  if [[ ! -e "${ROOT}/STOPPED.json" ]]; then
    print -r -- "{\"code\": \"SFL-stopped\", \"stage\": \"${STAGE}\", \"step\": \"${step}\", \"exit\": ${rc}, \"by\": \"the chain\", \"still_running\": [${running}], \"time\": \"$(date '+%Y-%m-%d %H:%M:%S')\"}" > "${ROOT}/STOPPED.json"
  fi
  say "STOPPED at ${step} (exit ${rc}); still running, not killed: [${running}]; nothing later starts"
  exit 2
}

free_gb() {      # the free disk under the data root in whole GB (CHAIN_FREE_GB stands in for it in a dry run)
  if [[ -n "${CHAIN_FREE_GB:-}" ]]; then
    print -r -- "${CHAIN_FREE_GB}"
  else
    df -k "${DATA}" | awk 'NR == 2 { printf "%d", $4 / 1048576 }'
  fi
}

preflight() {    # preflight NAME: A8 before a rendering launch: the render processes on the machine, then the disk guard
  local name="$1" gb
  local -a found
  found=("${(@f)$(pgrep -fl 'au_render_server|python.* -m learn\.' 2>/dev/null)}")
  found=("${(@)found:#}")
  say "preflight ${name}: ${#found} render-side processes running (pgrep -fl; the step waits for a free render slot itself)"
  for line in "${found[@]}"; do
    say "  ${line}"
  done
  gb="$(free_gb)"
  if (( gb < GUARD_GB )); then
    say "DISK GUARD: ${gb} GB free, under ${GUARD_GB} GB: ${name} is not launched; nothing is deleted"
    chain_stop "${name}" 75
  fi
  say "preflight ${name}: ${gb} GB free"
}

bg() {           # bg NAME CMD...: one background step; its pid in BG_PID and the PID file
  local name="$1"; shift
  say "start ${name}: $*"
  if [[ -n "${CHAIN_FAKE:-}" ]]; then
    if [[ "${CHAIN_FAIL:-}" == "${name}" ]]; then
      false &
    else
      sleep "${CHAIN_SLOW:-0}" &
    fi
  else
    "$@" >> "${LOGS}/${name}.log" 2>&1 &
  fi
  BG_PID=$!
  record "${BG_PID}" "${name}"
}

run() {          # run NAME CMD...: one step in the background (its PID recorded), waited on
  local name="$1"; shift
  bg "${name}" "$@"
  wait "${BG_PID}"
  local rc=$?
  (( rc == 0 )) || chain_stop "${name}" "${rc}"
}

render_run() {   # render_run NAME CMD...: a rendering step, after its preflight
  preflight "$1"
  run "$@"
}

shards() {       # shards NAME CMD...: CMD --shard k/3 for k = 0, 1, 2, each after its own preflight, then each waited on
  local name="$1"; shift
  local -a pids live
  local rc
  pids=()
  for k in 0 1 2; do
    preflight "${name}-${k}"
    bg "${name}-${k}" "$@" --shard "${k}/3"
    pids+=("${BG_PID}")
  done
  for k in 0 1 2; do
    wait "${pids[$((k + 1))]}"
    rc=$?
    if (( rc != 0 )); then
      live=()
      for p in "${pids[@]}"; do
        kill -0 "${p}" 2>/dev/null && live+=("${p}")
      done
      chain_stop "${name}-${k}" "${rc}" "${live[@]}"
    fi
  done
}

refuse_if_stopped() {
  if [[ -e "${ROOT}/STOPPED.json" || -e "${ROOT}/cell/stop.json" ]]; then
    say "a stop stands in ${ROOT}: every stage refuses"; exit 2
  fi
}

SC=(-m learn.board_stemfit_check)
DD=(--data-dir "${DATA}")

refuse_if_stopped
record "$$" "chain"
if [[ -z "${CHAIN_FAKE:-}" ]]; then
  caffeinate -i -w $$ &
  record "$!" "caffeinate"
fi
say "root ${ROOT}; data ${DATA}; repo ${REPO} at $(git -C "${REPO}" rev-parse --short HEAD 2>/dev/null)"

case "${STAGE}" in
  cell)
    [[ -e "${ROOT}/cell.DONE" ]] && { say "the cell stage is done"; exit 2; }
    if [[ -z "${CHAIN_FAKE:-}" && ! -e "${ROOT}/cell/plan.json" ]]; then
      say "no plan: run rows and plan, then seal phase_board_stemfit_lufs_plan"; exit 2
    fi
    render_run repro "${MAIN}" -u "${SC[@]}" repro "${DD[@]}"
    render_run first "${MAIN}" -u "${SC[@]}" search --shard 0/1 --first 2 "${DD[@]}"
    shards search "${MAIN}" -u "${SC[@]}" search "${DD[@]}"
    render_run rerun "${MAIN}" -u "${SC[@]}" search --shard 0/1 --rerun "${DD[@]}"
    shards score "${MAIN}" -u "${SC[@]}" score "${DD[@]}"
    run outcome "${MAIN}" -u "${SC[@]}" outcome "${DD[@]}"
    touch "${ROOT}/cell.DONE"
    say "CELL DONE: outcome.json written; raw hand-back, then the audit, then seal phase_board_stemfit_lufs_outcome"
    ;;
  *)
    say "unknown stage ${STAGE:-<none>}: only 'cell' exists (Phase A)"; exit 64 ;;
esac
