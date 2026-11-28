#!/bin/zsh
# docs/prior-tune-plan.md: the launcher for prior_tune's $LV commands (cache, equiv, train, val, screen) and
# tuned_run's (check, run), the prior probe's pattern: the command runs detached under nohup at nice 0
# (setopt no_bg_nice), kept awake by `caffeinate -i -w <pid>` (so no wrapper's command line names the venv and
# the idle count stays honest), and both PIDs are recorded at launch. Kill only the PIDs this file records.
#   learn/prior_tune_run.zsh train [--to N]        # prior_tune
#   learn/prior_tune_run.zsh tuned check           # tuned_run
setopt no_bg_nice
REPO=${0:A:h:h}
cd $REPO || exit 1
LV=~/ndsp-presets/tools/loudar-venv/bin/python
L=~/ndsp-presets/learn/trusted-data/pipeline-fix/fs/tune/logs
mkdir -p $L
unset PYTORCH_ENABLE_MPS_FALLBACK
export PYTHONUNBUFFERED=1
if [[ $1 == tuned ]]; then
  shift
  script=learn/tuned_run.py
else
  script=learn/prior_tune.py
fi
name=${1}-$(date '+%Y%m%d-%H%M%S')
nohup $LV $script "$@" > ${L}/${name}.log 2>&1 < /dev/null &
pid=$!
nohup caffeinate -i -w $pid > /dev/null 2>&1 < /dev/null &
cpid=$!
echo "${name} python ${pid} caffeinate ${cpid} log ${L}/${name}.log commit $(git rev-parse --short HEAD) $(date '+%F %T')" >> ${L}/pids.txt
echo $pid > ${L}/${name}.pid
echo "${name}: python ${pid}, caffeinate ${cpid}, log ${L}/${name}.log"
