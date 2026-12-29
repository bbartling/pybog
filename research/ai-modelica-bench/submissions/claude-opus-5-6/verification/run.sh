#!/bin/bash
# Runs inside the PyBog toolchain image. Submission folder at /sub (read only), results in $OUT.
#   run.sh <attempt_0|final> <buildings14|standard231>
set -e
STAGE=$1; P=/opt/pybog/profiles/$2; OUT=${OUT:-/tmp/out}/$STAGE-$2
declare -A STOP=([T1]=2500 [T2]=7000 [T3]=15000 [T4]=1000 [T5]=15000 [T6]=3456000)
mkdir -p "$OUT"
failed=0
for t in T1 T2 T3 T4 T5 T6; do
  rm -f "$OUT/$t.csv" "$OUT/$t.log"
  w=$(mktemp -d); cd "$w"
  # OpenModelica requires the folder of package.mo to carry the package name.
  cp -r "/sub/$t/$STAGE" AIBench
  python3 - "$t" <<'PY'
import re, sys
s = open("/sub/verification/AIBenchCheck.mo").read()
body = re.search(r"  model %s .*?end %s;\n" % (sys.argv[1], sys.argv[1]), s, re.S).group(0)
open("check.mo", "w").write("package AIBenchCheck\n" + body + "end AIBenchCheck;\n")
PY
  cat > c.mos <<X
setModelicaPath("$P");
loadFile("$P/Modelica/package.mo"); loadFile("$P/Buildings/package.mo");
loadFile("AIBench/package.mo"); loadFile("check.mo"); getErrorString();
simulate(AIBenchCheck.$t, stopTime=${STOP[$t]}, numberOfIntervals=1000, tolerance=1e-6, outputFormat="csv");
getErrorString();
X
  omc c.mos > "$OUT/$t.log" 2>&1 || true
  cp AIBenchCheck.${t}_res.csv "$OUT/$t.csv" && echo "$t simulated" || { echo "$t FAILED"; tail -30 "$OUT/$t.log"; failed=1; }
done
exit $failed
