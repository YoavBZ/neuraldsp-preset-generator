#!/bin/zsh
# brd-rebuild-2's chain (U5 of the rebuild-retrain plan; ledger `board` `phase_board_retrain`). One stage a launch; each
# stage self-gates: a failed step leaves STOPPED.json (the step's own, or the chain's) and nothing later starts.
#
#   zsh learn/stem_pairs_chain.zsh pairs [--data D] [--root R] [--smoke N]   # zero renders: pool, plan, P1, windows, bank, P2
#   (then seal phase_board_retrain_pairs: plan.json's and leak.json's sha256, committed and pushed to origin/board)
#   zsh learn/stem_pairs_chain.zsh data  [--data D] [--root R]               # renders (3 shards), P3, stems (MPS + CPU), P4
#   zsh learn/stem_pairs_chain.zsh train [--data D] [--root R]               # U2: the two nets, then nets.json
#   zsh learn/stem_pairs_chain.zsh board [--data D] [--root R]               # U3: assign and preview (zero renders)
#
# Launch (the plan's section 5): zsh -c 'setopt no_bg_nice; nohup zsh learn/stem_pairs_chain.zsh data --data ~/ndsp-presets
#   > LOG 2>&1 &'. The chain keeps the Mac awake itself (caffeinate -w on its own pid) and never puts caffeinate in front
#   of a python (the review's amendment 1). PIDs go to the PID file (--pids, default the root's pids.txt).
#
# Test hooks (tests/test_stem_pairs_chain.py): CHAIN_FAKE=1 runs `true` in place of every step (printing it), and
# CHAIN_FAIL=<step name> makes that step fail.

setopt no_bg_nice pipe_fail no_unset

STAGE="${1:-}"
shift || true
DATA="${HOME}/ndsp-presets"
ROOT=""
SMOKE=""
PIDS=""
while (( $# > 0 )); do
  case "$1" in
    --data) DATA="$2"; shift 2 ;;
    --root) ROOT="$2"; shift 2 ;;
    --smoke) SMOKE="$2"; shift 2 ;;
    --pids) PIDS="$2"; shift 2 ;;
    *) print -u2 "unknown argument: $1"; exit 64 ;;
  esac
done
[[ -n "${ROOT}" ]] || ROOT="${DATA}/learn/stem-pairs"
[[ -n "${PIDS}" ]] || PIDS="${ROOT}/pids.txt"
REPO="${0:A:h:h}"
MAIN="${CHAIN_MAIN:-/Users/yoavbz/projects/neuraldsp-preset-generator/.venv/bin/python}"
MSST="${CHAIN_MSST:-${DATA}/tools/msst-venv/bin/python}"
LOGS="${ROOT}/logs"
LAUNCH_GB=30
mkdir -p "${ROOT}" "${LOGS}"
cd "${REPO}" || exit 70

say() { print -r -- "$(date '+%Y-%m-%d %H:%M:%S') [${STAGE}] $*"; }

chain_stop() {   # the chain's own STOPPED.json when a step failed without writing one
  local step="$1" rc="$2"
  if [[ ! -e "${ROOT}/STOPPED.json" ]]; then
    print -r -- "{\"code\": \"BRDT-stopped\", \"stage\": \"${STAGE}\", \"step\": \"${step}\", \"exit\": ${rc}, \"by\": \"the chain\", \"time\": \"$(date '+%Y-%m-%d %H:%M:%S')\"}" > "${ROOT}/STOPPED.json"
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

refuse_if_stopped() {
  if [[ -e "${ROOT}/STOPPED.json" ]]; then
    say "STOPPED.json stands in ${ROOT}: every stage refuses"; exit 2
  fi
}

free_gb() { df -k "${DATA}" | awk 'NR==2 {printf "%d", $4 * 1024 / 1e9}'; }

SP=(-m learn.stem_pairs --data "${DATA}" --root "${ROOT}")
refuse_if_stopped
[[ -z "${CHAIN_FAKE:-}" ]] && { caffeinate -i -w $$ & }
say "root ${ROOT}; data ${DATA}; repo ${REPO} at $(git -C "${REPO}" rev-parse --short HEAD 2>/dev/null)"

case "${STAGE}" in
  pairs)
    if [[ -n "${SMOKE}" ]]; then
      run pool "${MAIN}" -u "${SP[@]}" pool --smoke "${SMOKE}"
    else
      run pool "${MAIN}" -u "${SP[@]}" pool
    fi
    run plan "${MAIN}" -u "${SP[@]}" plan
    run verify-pairs "${MAIN}" -u "${SP[@]}" verify --stage pairs
    run windows "${MAIN}" -u "${SP[@]}" windows
    run bank "${MAIN}" -u "${SP[@]}" bank
    run verify-inputs "${MAIN}" -u "${SP[@]}" verify --stage inputs
    touch "${ROOT}/pairs.DONE"
    say "PAIRS DONE: seal phase_board_retrain_pairs next (plan.json and leak.json), then launch the data stage"
    ;;
  data)
    [[ -e "${ROOT}/pairs.DONE" ]] || { say "the pairs stage is not done"; exit 2; }
    if [[ -z "${CHAIN_FAKE:-}" ]] && (( $(free_gb) < LAUNCH_GB )); then
      say "free disk $(free_gb) GB, under the ${LAUNCH_GB} GB launch rule (N3): not launched"; exit 2
    fi
    pids=()
    for k in 0 1 2; do
      bg "render-${k}" "${MAIN}" -u "${SP[@]}" render --shard "${k}/3"
      pids+=("${BG_PID}")
    done
    rc=0
    for k in 0 1 2; do
      wait "${pids[$((k + 1))]}" || rc=$?
      (( rc == 0 )) || chain_stop "render-${k}" "${rc}"
    done
    run verify-renders "${MAIN}" -u "${SP[@]}" verify --stage renders
    rm -f "${ROOT}/build.ready"
    : > "${ROOT}/build-pids.txt"
    bg build-mps "${MSST}" -u "${SP[@]}" build --device mps --order asc --ready "${ROOT}/build.ready" \
      --siblings "${ROOT}/build-pids.txt"
    mps_pid="${BG_PID}"
    print -r -- "${mps_pid} build-mps" >> "${ROOT}/build-pids.txt"
    if [[ -z "${CHAIN_FAKE:-}" ]]; then
      while [[ ! -e "${ROOT}/build.ready" ]] && kill -0 "${mps_pid}" 2>/dev/null; do sleep 10; done
    fi
    bg build-cpu "${MSST}" -u "${SP[@]}" build --device cpu --order desc --siblings "${ROOT}/build-pids.txt"
    cpu_pid="${BG_PID}"
    print -r -- "${cpu_pid} build-cpu" >> "${ROOT}/build-pids.txt"
    wait "${mps_pid}" || chain_stop build-mps $?
    wait "${cpu_pid}" || chain_stop build-cpu $?
    run verify-stems "${MSST}" -u "${SP[@]}" verify --stage stems
    touch "${ROOT}/data.DONE"
    say "DATA DONE: data.json written"
    ;;
  train)
    [[ -e "${ROOT}/data.DONE" ]] || { say "the data stage is not done"; exit 2; }
    run train-no1 "${MSST}" -u -m learn.direc_stem --data "${DATA}" --root "${ROOT}" train --net stemfit-no1 --device mps
    run train-no24 "${MSST}" -u -m learn.direc_stem --data "${DATA}" --root "${ROOT}" train --net stemfit-no24 --device mps
    run nets "${MSST}" -u -m learn.direc_stem --data "${DATA}" --root "${ROOT}" nets
    touch "${ROOT}/train.DONE"
    say "TRAIN DONE: seal phase_board_retrain_nets next"
    ;;
  board)
    [[ -e "${ROOT}/train.DONE" ]] || { say "the train stage is not done"; exit 2; }
    run assign "${MAIN}" -u -m learn.board_retrain_run --data "${DATA}" assign
    run preview "${MSST}" -u -m learn.board_retrain_run --data "${DATA}" preview
    touch "${ROOT}/board.DONE"
    say "BOARD (zero renders) DONE: seal phase_board_retrain_preview next; the search follows under U3's own commands"
    ;;
  *)
    print -u2 "usage: zsh learn/stem_pairs_chain.zsh pairs|data|train|board [--data D] [--root R] [--smoke N] [--pids F]"
    exit 64 ;;
esac
