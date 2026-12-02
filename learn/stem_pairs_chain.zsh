#!/bin/zsh
# brd-rebuild-2's chain (U5 of the rebuild-retrain plan; ledger `board` `phase_board_retrain`). One stage a launch; each
# stage self-gates: a failed step leaves STOPPED.json (the step's own, or the chain's) and nothing later starts.
#
#   zsh learn/stem_pairs_chain.zsh pairs [--data D] [--root R] [--smoke N]   # zero renders: pool, plan, P1, windows, bank, P2
#   (then seal phase_board_retrain_pairs: plan.json's and leak.json's sha256, committed and pushed to origin/board)
#   zsh learn/stem_pairs_chain.zsh data  [--data D] [--root R]               # renders (3 shards), P3, stems (MPS + CPU), P4
#   zsh learn/stem_pairs_chain.zsh train [--data D] [--root R] [--train-smoke STEPS]   # U2: the two nets, nets.json
#   (then seal phase_board_retrain_nets)
#   zsh learn/stem_pairs_chain.zsh board [--data D]                          # U3 and U4, in four segments
#
# The board stage stops at each of its four seals (review C, binding fix 2): after `preview` (seal _preview), after
#   `plan` (seal _plan), after `answers` (seal the entry, both roots), after `page` (seal the key). At each stop it
#   writes ROOT/board-seal-<name>.txt holding the sealed file's sha256 and exits 0; the next launch of `board` runs the
#   next segment (each U3/U4 step refuses on its own until its seal is on origin/board). No script here runs git: the
#   orchestrator, or the agent running the stage, commits and pushes each seal. A score hold (BRDT-held) ends the stage
#   before the page with ROOT/board-held.txt.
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
TRAIN_SMOKE=""
while (( $# > 0 )); do
  case "$1" in
    --data) DATA="$2"; shift 2 ;;
    --root) ROOT="$2"; shift 2 ;;
    --smoke) SMOKE="$2"; shift 2 ;;
    --pids) PIDS="$2"; shift 2 ;;
    --train-smoke) TRAIN_SMOKE="$2"; shift 2 ;;
    *) print -u2 "unknown argument: $1"; exit 64 ;;
  esac
done
[[ -n "${ROOT}" ]] || ROOT="${DATA}/learn/stem-pairs"
[[ -n "${PIDS}" ]] || PIDS="${ROOT}/pids.txt"
REPO="${0:A:h:h}"
MAIN="${CHAIN_MAIN:-/Users/yoavbz/projects/neuraldsp-preset-generator/.venv/bin/python}"
MSST="${CHAIN_MSST:-${DATA}/tools/msst-venv/bin/python}"
TORCH_PY="${CHAIN_TORCH:-${DATA}/tools/demucs-venv/bin/python}"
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
    TR=(-m learn.direc_stem)
    TA=(--data-dir "${DATA}")
    [[ -n "${TRAIN_SMOKE}" ]] && TA+=(--smoke)
    TS=()
    [[ -n "${TRAIN_SMOKE}" ]] && TS=(--steps "${TRAIN_SMOKE}")
    # The CPU, 6 threads (ledger phase_board_retrain_trainer_cpu, the orchestrator's call after the smoke run). The
    # trainer itself waits until no render and no separation runs (direc_stem.wait_clear): never beside them.
    export OMP_NUM_THREADS=6
    say "the trainer on the CPU (OMP_NUM_THREADS=${OMP_NUM_THREADS}); it waits for renders and separations to end"
    # Each trainer in the background, its pid in the PID file (--pids; the launch passes the night's retrain-pids.txt),
    # then waited on: a non-zero exit stops the chain as `run` does.
    for net in stemfit-no1 stemfit-no24; do
      bg "train-${net#stemfit-}" "${MSST}" -u "${TR[@]}" train --net "${net}" --device cpu "${TA[@]}" "${TS[@]}"
      tpid="${BG_PID}"
      wait "${tpid}" || chain_stop "train-${net#stemfit-}" $?
      say "train-${net#stemfit-} (pid ${tpid}) exited 0"
    done
    run nets "${MSST}" -u "${TR[@]}" nets "${TA[@]}"
    touch "${ROOT}/train.DONE"
    say "TRAIN DONE: seal phase_board_retrain_nets next (nets.json)"
    # P6, diagnostic only (never a stop, never a branch: R4): the kept nets against October folds 0 and 2 by class.
    say "step p6: ${MSST} -u ${TR[*]} eval --device cpu ${TA[*]}"
    if [[ -z "${CHAIN_FAKE:-}" ]]; then
      "${MSST}" -u "${TR[@]}" eval --device cpu "${TA[@]}" >> "${LOGS}/p6.log" 2>&1 \
        && say "P6 done: train/<net>/eval.json" || say "P6 failed (diagnostic only; see ${LOGS}/p6.log)"
    fi
    ;;
  board)
    [[ -e "${ROOT}/train.DONE" ]] || { say "the train stage is not done"; exit 2; }
    BR=(-m learn.board_retrain_run)
    BD=(--data-dir "${DATA}")
    RD=(-m learn.board_retrain_read)
    PREVIEW="${DATA}/learn/stem-pairs/preview.json"
    BPLAN="${DATA}/board/retrain/plan.json"
    ENTRY_B="${DATA}/board/entries/brd-rebuild-2/entry.json"
    ENTRY_S="${DATA}/board-screen/entries/brd-rebuild-2/entry.json"
    KEY="${DATA}/board/reads/brdt-1/key.json"
    HOLD="${DATA}/board/reads/brdt-1/hold.json"
    sha() { [[ -n "${CHAIN_FAKE:-}" ]] && { print -r -- "fake"; return 0; }; shasum -a 256 "$1" | awk '{print $1}'; }
    seal_stop() {   # seal_stop NAME KEY FILE...: the marker with each file's sha256, then exit 0 (a planned stop)
      local name="$1" key="$2"; shift 2
      { print -r -- "seal ${key} next; commit and push it to origin/board, then relaunch the board stage"
        for f in "$@"; do print -r -- "$(sha "${f}")  ${f}"; done; } > "${ROOT}/board-seal-${name}.txt"
      say "SEAL STOP (${name}): ${key}; marker ${ROOT}/board-seal-${name}.txt"
      exit 0
    }
    if [[ ! -e "${ROOT}/board-seal-preview.txt" ]]; then
      run assign "${MAIN}" -u "${BR[@]}" assign "${BD[@]}"
      run preview env OMP_NUM_THREADS=2 "${TORCH_PY}" -u "${BR[@]}" preview "${BD[@]}"
      seal_stop preview phase_board_retrain_preview "${PREVIEW}"
    elif [[ ! -e "${ROOT}/board-seal-plan.txt" ]]; then
      run rebuild-di env OMP_NUM_THREADS=2 "${TORCH_PY}" -u "${BR[@]}" rebuild-di "${BD[@]}"
      run carriers "${MAIN}" -u "${BR[@]}" carriers "${BD[@]}"
      run board-plan "${MAIN}" -u "${BR[@]}" plan "${BD[@]}"
      seal_stop plan phase_board_retrain_plan "${BPLAN}"
    elif [[ ! -e "${ROOT}/board-seal-entry.txt" ]]; then
      run search-first "${MAIN}" -u "${BR[@]}" search --shard 0/1 --first 2 "${BD[@]}"
      spids=()
      for k in 0 1 2; do
        bg "search-${k}" "${MAIN}" -u "${BR[@]}" search --shard "${k}/3" "${BD[@]}"
        spids+=("${BG_PID}")
      done
      for k in 0 1 2; do wait "${spids[$((k + 1))]}" || chain_stop "search-${k}" $?; done
      run answers "${MAIN}" -u "${BR[@]}" answers "${BD[@]}"
      seal_stop entry phase_board_entry_brd-rebuild-2 "${ENTRY_B}" "${ENTRY_S}"
    elif [[ ! -e "${ROOT}/board-seal-key.txt" ]]; then
      rpids=()
      for k in 0 1 2; do
        bg "board-render-${k}" "${MAIN}" -u "${BR[@]}" render --shard "${k}/3" "${BD[@]}"
        rpids+=("${BG_PID}")
      done
      for k in 0 1 2; do wait "${rpids[$((k + 1))]}" || chain_stop "board-render-${k}" $?; done
      run score "${MAIN}" -u "${BR[@]}" score "${BD[@]}"
      run hold "${MAIN}" -u "${RD[@]}" hold "${BD[@]}"
      if [[ -z "${CHAIN_FAKE:-}" ]] && "${MAIN}" -c "import json,sys; sys.exit(0 if json.load(open(sys.argv[1]))['hold'] else 1)" "${HOLD}"; then
        print -r -- "BRDT-held by the score: no page unless the user asks (hold --user-yes); hold.json $(sha "${HOLD}")" > "${ROOT}/board-held.txt"
        say "BRDT-HELD: the score holds the page; see ${ROOT}/board-held.txt"
        exit 0
      fi
      run page "${MAIN}" -u "${RD[@]}" page "${BD[@]}"
      touch "${ROOT}/board.DONE"
      seal_stop key phase_board_read_brdt-1 "${KEY}"
    else
      say "every board seal stop is passed: the page waits to be published and read"
    fi
    ;;
  *)
    print -u2 "usage: zsh learn/stem_pairs_chain.zsh pairs|data|train|board [--data D] [--root R] [--smoke N] [--pids F] [--train-smoke STEPS]"
    exit 64 ;;
esac
