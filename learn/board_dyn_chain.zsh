#!/bin/zsh
# brd-dyn's chain (U6 of the brd-dyn plan; ledger `board` `phase_board_dyn`). One stage a launch; each stage self-gates:
# a failed step leaves STOPPED.json under the root (the step's own coded stop sits in premise/stop.json) and nothing
# later starts. Only the `premise` stage exists now (O1: the later stages `fit`, `stored`, `songs` and `entry` come with
# U2 to U5, after P1's cell says DYNP-level).
#
#   (zero renders, before the launch, at the frozen commit:)
#   $MAIN -m learn.board_dyn_check rows --data-dir D; $MAIN -m learn.board_dyn_check plan --data-dir D
#   (then seal phase_board_dyn_premise: plan.json's and rows.json's sha256, committed and pushed to origin/board)
#   zsh learn/board_dyn_chain.zsh premise [--data D] [--root R] [--pids FILE]
#
# The premise stage: repro (A6, 4 renders), then dyn-true-di (the first two alone, the three shards, the reruns, the
# scores in three shards), then need-level: exit 0 runs dyn-true-level the same way, exit 10 ends the rows (the cell is
# final); then the outcome (DYNP, outcome.json) and premise.DONE. Every search and score step waits for a render slot
# itself (at most 3 render processes on the machine).
#
# Launch: zsh -c 'setopt no_bg_nice; nohup zsh learn/board_dyn_chain.zsh premise --data ~/ndsp-presets > LOG 2>&1 &'.
# The chain keeps the Mac awake itself (caffeinate -w on its own pid) and never puts caffeinate in front of a python.
# PIDs go to the PID file (--pids; default <data>/handover/<date>/brd-dyn-pids.txt).
#
# Test hooks (tests/test_board_dyn_chain.py): CHAIN_FAKE=1 runs `true` in place of every step (printing it),
# CHAIN_FAIL=<step name> makes that step fail, CHAIN_LEVEL=0|10 is need-level's exit in a dry run (default 0).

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
[[ -n "${ROOT}" ]] || ROOT="${DATA}/board-dyn"
[[ -n "${PIDS}" ]] || PIDS="${DATA}/handover/$(date '+%Y-%m-%d')/brd-dyn-pids.txt"
REPO="${0:A:h:h}"
MAIN="${CHAIN_MAIN:-/Users/yoavbz/projects/neuraldsp-preset-generator/.venv/bin/python}"
LOGS="${ROOT}/logs"
mkdir -p "${ROOT}" "${LOGS}" "${PIDS:h}"
cd "${REPO}" || exit 70

say() { print -r -- "$(date '+%Y-%m-%d %H:%M:%S') [${STAGE}] $*"; }

chain_stop() {   # the chain's own STOPPED.json when a step failed
  local step="$1" rc="$2"
  if [[ ! -e "${ROOT}/STOPPED.json" ]]; then
    print -r -- "{\"code\": \"DYNP-stopped\", \"stage\": \"${STAGE}\", \"step\": \"${step}\", \"exit\": ${rc}, \"by\": \"the chain\", \"time\": \"$(date '+%Y-%m-%d %H:%M:%S')\"}" > "${ROOT}/STOPPED.json"
  fi
  say "STOPPED at ${step} (exit ${rc}); nothing later starts"
  exit 2
}

run() {          # run NAME CMD...: one foreground step
  local name="$1"; shift
  say "step ${name}: $*"
  if [[ -n "${CHAIN_FAKE:-}" ]]; then
    [[ "${CHAIN_FAIL:-}" == "${name}" ]] && chain_stop "${name}" 1
    return 0
  fi
  "$@" >> "${LOGS}/${name}.log" 2>&1
  local rc=$?
  (( rc == 0 )) || chain_stop "${name}" "${rc}"
}

bg() {           # bg NAME CMD...: one background step; its pid in BG_PID and the PID file
  local name="$1"; shift
  say "start ${name}: $*"
  if [[ -n "${CHAIN_FAKE:-}" ]]; then
    if [[ "${CHAIN_FAIL:-}" == "${name}" ]]; then false & else true & fi
  else
    "$@" >> "${LOGS}/${name}.log" 2>&1 &
  fi
  BG_PID=$!
  print -r -- "${BG_PID} ${name} (stage ${STAGE}, root ${ROOT}) $(date '+%Y-%m-%d %H:%M:%S')" >> "${PIDS}"
}

shards() {       # shards NAME CMD...: CMD --shard k/3 for k = 0, 1, 2 in the background, then each waited on
  local name="$1"; shift
  local -a pids
  pids=()
  for k in 0 1 2; do
    bg "${name}-${k}" "$@" --shard "${k}/3"
    pids+=("${BG_PID}")
  done
  for k in 0 1 2; do
    wait "${pids[$((k + 1))]}" || chain_stop "${name}-${k}" $?
  done
}

refuse_if_stopped() {
  if [[ -e "${ROOT}/STOPPED.json" || -e "${ROOT}/premise/stop.json" ]]; then
    say "a stop stands in ${ROOT}: every stage refuses"; exit 2
  fi
}

DC=(-m learn.board_dyn_check)
DD=(--data-dir "${DATA}")

one_row() {      # one_row ROW: the first two alone, the three shards, one rerun pass, the scores
  local row="$1" short="${1#dyn-true-}"
  run "first-${short}" "${MAIN}" -u "${DC[@]}" search --row "${row}" --shard 0/1 --first 2 "${DD[@]}"
  shards "search-${short}" "${MAIN}" -u "${DC[@]}" search --row "${row}" "${DD[@]}"
  run "rerun-${short}" "${MAIN}" -u "${DC[@]}" search --row "${row}" --shard 0/1 --rerun "${DD[@]}"
  shards "score-${short}" "${MAIN}" -u "${DC[@]}" score --row "${row}" "${DD[@]}"
}

refuse_if_stopped
[[ -z "${CHAIN_FAKE:-}" ]] && { caffeinate -i -w $$ & }
say "root ${ROOT}; data ${DATA}; repo ${REPO} at $(git -C "${REPO}" rev-parse --short HEAD 2>/dev/null)"

case "${STAGE}" in
  premise)
    [[ -e "${ROOT}/premise.DONE" ]] && { say "the premise stage is done"; exit 2; }
    if [[ -z "${CHAIN_FAKE:-}" && ! -e "${ROOT}/premise/plan.json" ]]; then
      say "no premise plan: run rows and plan, then seal phase_board_dyn_premise"; exit 2
    fi
    run repro "${MAIN}" -u "${DC[@]}" repro "${DD[@]}"
    one_row dyn-true-di
    say "step need-level: ${MAIN} -u ${DC[*]} need-level ${DD[*]}"
    if [[ -n "${CHAIN_FAKE:-}" ]]; then
      [[ "${CHAIN_FAIL:-}" == "need-level" ]] && chain_stop need-level 1
      lrc="${CHAIN_LEVEL:-0}"
    else
      "${MAIN}" -u "${DC[@]}" need-level "${DD[@]}" >> "${LOGS}/need-level.log" 2>&1
      lrc=$?
    fi
    case "${lrc}" in
      0) say "DYNP calls dyn-true-level"; one_row dyn-true-level ;;
      10) say "DYNP does not call dyn-true-level: the cell is final" ;;
      *) chain_stop need-level "${lrc}" ;;
    esac
    run outcome "${MAIN}" -u "${DC[@]}" outcome --phase premise "${DD[@]}"
    touch "${ROOT}/premise.DONE"
    say "PREMISE DONE: outcome.json written; raw hand-back, then the audit, then seal phase_board_dyn_premise_outcome"
    ;;
  *)
    say "unknown stage ${STAGE:-<none>}: only 'premise' exists (O1)"; exit 64 ;;
esac
