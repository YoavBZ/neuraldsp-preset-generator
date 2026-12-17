#!/bin/zsh
# brd-dial's fan chain (U3 and U4 of the brd-dial plan; ledger `board` `phase_board_dial_pilot_amend`). One stage a
# launch; each stage self-gates: a failed step leaves STOPPED.json under the root and nothing later starts.
#
#   (zero renders, before the launch: `dial_fans draw --part P`, then its sha256 merged as the part's draw key)
#   zsh learn/dial_fans_chain.zsh smoke [--part pilot] [--data D] [--pids FILE]   # 12 examples, the checks
#   zsh learn/dial_fans_chain.zsh fans  [--part pilot|batch<n>] [--data D] [--pids FILE]
#   zsh learn/dial_fans_chain.zsh train [--part pilot|batch<n>] [--data D] [--pids FILE]
#   zsh learn/dial_fans_chain.zsh refit [--part pilot|batch<n>] [--data D] [--pids FILE]   # after a DHR-capped read
#
# smoke: the sealed draw's first 12 examples: bank, one render shard, verify renders, then (idle asserted) the
# separations and verify stems in the msst venv, the features; smoke.DONE. fans (the pilot needs smoke.DONE): verify
# draw, bank, three render shards (each takes its own render slot: at most 3 render processes on the machine), verify
# renders, then (idle asserted: no render, no other MPS job) the separations, the features in three CPU shards and
# verify stems; fans.DONE. train: (idle asserted) the gradient check (the pilot only), the fits, the read; read.DONE.
# refit (only after a DHR-capped read): (idle asserted) the capped fits again at the cap 200 and the read, once, into
# reads/<part>-cap200.
#
# One MPS job, never beside a render (review minor 14(d)): the chain runs the stages' steps one after another, and
# `dial_fans idle` (no render and no other MPS job, this process's own tree left out) must pass right before every
# separation step and every training step; the steps check it again themselves (dial_fans.sep_machine_check,
# dial_read.machine_check).
#
# Launch: zsh -c 'setopt no_bg_nice; nohup zsh learn/dial_fans_chain.zsh fans --part pilot --data ~/ndsp-presets
# > LOG 2>&1 &'. The chain keeps the Mac awake itself (caffeinate -w on its own pid) and never puts caffeinate in front
# of a python. PIDs: the chain's own, its caffeinate's and every python step's go to the PID file (--pids; default
# <data>/handover/<date>/brd-dial-pids.txt). When a shard fails, the chain stops without killing its siblings:
# STOPPED.json names the ones still running, and only those recorded PIDs may be killed.
#
# Test hooks (tests/test_dial_fans_chain.py): CHAIN_FAKE=1 runs `true` in place of every step (printing it),
# CHAIN_FAIL=<step name> makes that step fail.

setopt no_bg_nice pipe_fail no_unset

STAGE="${1:-}"
shift || true
DATA="${HOME}/ndsp-presets"
PART="pilot"
PIDS=""
while (( $# > 0 )); do
  case "$1" in
    --data) DATA="$2"; shift 2 ;;
    --part) PART="$2"; shift 2 ;;
    --pids) PIDS="$2"; shift 2 ;;
    *) print -u2 "unknown argument: $1"; exit 64 ;;
  esac
done
[[ -n "${PIDS}" ]] || PIDS="${DATA}/handover/$(date '+%Y-%m-%d')/brd-dial-pids.txt"
REPO="${0:A:h:h}"
MAIN="${CHAIN_MAIN:-${HOME}/projects/neuraldsp-preset-generator/.venv/bin/python}"
MSST="${CHAIN_MSST:-${HOME}/ndsp-presets/tools/msst-venv/bin/python}"
ROOT="${DATA}/board-dial/${PART}"
[[ "${STAGE}" == "smoke" ]] && ROOT="${DATA}/board-dial/${PART}-smoke"
LOGS="${ROOT}/logs"
mkdir -p "${ROOT}" "${LOGS}" "${PIDS:h}"
cd "${REPO}" || exit 70

say() { print -r -- "$(date '+%Y-%m-%d %H:%M:%S') [${STAGE} ${PART}] $*"; }

record() {       # record PID NAME: one line in the PID file
  print -r -- "$1 $2 (stage ${STAGE}, part ${PART}) $(date '+%Y-%m-%d %H:%M:%S')" >> "${PIDS}"
}

chain_stop() {   # chain_stop STEP RC [RUNNING_PIDS...]: the chain's own STOPPED.json; running siblings named, not killed
  local step="$1" rc="$2"
  shift 2
  local running="${(j:, :)@}"
  if [[ ! -e "${ROOT}/STOPPED.json" ]]; then
    print -r -- "{\"stage\": \"${STAGE}\", \"part\": \"${PART}\", \"step\": \"${step}\", \"exit\": ${rc}, \"by\": \"the chain\", \"still_running\": [${running}], \"time\": \"$(date '+%Y-%m-%d %H:%M:%S')\"}" > "${ROOT}/STOPPED.json"
  fi
  say "STOPPED at ${step} (exit ${rc}); still running, not killed: [${running}]; nothing later starts"
  exit 2
}

bg() {           # bg NAME CMD...: one background step; its pid in BG_PID and the PID file
  local name="$1"; shift
  say "start ${name}: $*"
  if [[ -n "${CHAIN_FAKE:-}" ]]; then
    if [[ "${CHAIN_FAIL:-}" == "${name}" ]]; then
      false &
    else
      true &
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

shards() {       # shards NAME CMD...: CMD --shard k/3 for k = 0, 1, 2 in the background, then each waited on
  local name="$1"; shift
  local -a pids live
  local rc
  pids=()
  for k in 0 1 2; do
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

idle() {         # idle NAME: the one-MPS-job assertion right before a separation or a training step
  run "idle-$1" "${MAIN}" -m learn.dial_fans idle --data-dir "${DATA}"
}

refuse_if_stopped() {
  if [[ -e "${ROOT}/STOPPED.json" ]]; then
    say "a stop stands in ${ROOT}: every stage refuses"; exit 2
  fi
}

DF=(-m learn.dial_fans)
DR=(-m learn.dial_read)
DD=(--data-dir "${DATA}")
PP=(--part "${PART}")

refuse_if_stopped
record "$$" "chain"
if [[ -z "${CHAIN_FAKE:-}" ]]; then
  caffeinate -i -w $$ &
  record "$!" "caffeinate"
fi
say "root ${ROOT}; data ${DATA}; repo ${REPO} at $(git -C "${REPO}" rev-parse --short HEAD 2>/dev/null)"

case "${STAGE}" in
  smoke)
    [[ -e "${ROOT}/smoke.DONE" ]] && { say "the smoke run is done"; exit 2; }
    run bank "${MAIN}" -u "${DF[@]}" bank "${PP[@]}" --smoke "${DD[@]}"
    run render "${MAIN}" -u "${DF[@]}" render "${PP[@]}" --smoke --shard 0/1 "${DD[@]}"
    run verify-renders "${MAIN}" -u "${DF[@]}" verify --stage renders "${PP[@]}" --smoke "${DD[@]}"
    idle separate
    run separate "${MSST}" -u "${DF[@]}" separate "${PP[@]}" --smoke "${DD[@]}"
    run features "${MAIN}" -u "${DF[@]}" features "${PP[@]}" --smoke --shard 0/1 "${DD[@]}"
    run verify-stems "${MSST}" -u "${DF[@]}" verify --stage stems "${PP[@]}" --smoke "${DD[@]}"
    touch "${ROOT}/smoke.DONE"
    say "SMOKE DONE: verify.json under ${ROOT}"
    ;;
  fans)
    [[ -e "${ROOT}/fans.DONE" ]] && { say "the fans of ${PART} are built"; exit 2; }
    if [[ "${PART}" == "pilot" && -z "${CHAIN_FAKE:-}" && ! -e "${DATA}/board-dial/pilot-smoke/smoke.DONE" ]]; then
      say "the smoke run has not passed: run the smoke stage first"; exit 2
    fi
    run verify-draw "${MAIN}" -u "${DF[@]}" verify --stage draw "${PP[@]}" "${DD[@]}"
    run bank "${MAIN}" -u "${DF[@]}" bank "${PP[@]}" "${DD[@]}"
    shards render "${MAIN}" -u "${DF[@]}" render "${PP[@]}" "${DD[@]}"
    run verify-renders "${MAIN}" -u "${DF[@]}" verify --stage renders "${PP[@]}" "${DD[@]}"
    idle separate
    run separate "${MSST}" -u "${DF[@]}" separate "${PP[@]}" "${DD[@]}"
    shards features "${MAIN}" -u "${DF[@]}" features "${PP[@]}" "${DD[@]}"
    run verify-stems "${MSST}" -u "${DF[@]}" verify --stage stems "${PP[@]}" "${DD[@]}"
    touch "${ROOT}/fans.DONE"
    say "FANS DONE: ${PART}; then train"
    ;;
  train)
    [[ -e "${ROOT}/read.DONE" ]] && { say "the read up to ${PART} is done"; exit 2; }
    if [[ -z "${CHAIN_FAKE:-}" && ! -e "${ROOT}/fans.DONE" ]]; then
      say "the fans of ${PART} are not built"; exit 2
    fi
    idle train
    [[ "${PART}" == "pilot" ]] && run gradcheck "${MSST}" -u "${DR[@]}" pilot-gradcheck --upto "${PART}" "${DD[@]}"
    run fit "${MSST}" -u "${DR[@]}" pilot-fit --upto "${PART}" "${DD[@]}"
    run read "${MSST}" -u "${DR[@]}" pilot-read --upto "${PART}" "${DD[@]}"
    touch "${ROOT}/read.DONE"
    say "READ DONE: report.json under ${DATA}/board-dial/reads/${PART}; raw hand-back, then the audit"
    ;;
  refit)
    # DHR-capped only (board_dial.DHR_CAPPED_THEN): the capped fits again at the cap 200, the read once, a new folder
    RROOT="${DATA}/board-dial/reads/${PART}-cap200"
    [[ -e "${RROOT}/report.json" ]] && { say "the re-fit read of ${PART} is done: no second re-fit"; exit 2; }
    idle refit
    run fit "${MSST}" -u "${DR[@]}" pilot-fit --upto "${PART}" --refit "${DD[@]}"
    run read "${MSST}" -u "${DR[@]}" pilot-read --upto "${PART}" --refit "${DD[@]}"
    say "REFIT READ DONE: report.json under ${RROOT}; raw hand-back, then the audit"
    ;;
  *)
    say "unknown stage ${STAGE:-<none>}: smoke, fans, train or refit"; exit 64 ;;
esac
