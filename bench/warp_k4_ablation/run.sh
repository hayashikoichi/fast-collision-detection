#!/usr/bin/env bash
# Run from the pinned repository root after building the Warp oracle.
set -euo pipefail
src="$PWD/bench/warp_k4_ablation"
export PYTHONPATH="$PWD/python"
work=$(mktemp -d)
echo "Writing probes and results to $work"
cd "$work"
export PYTHONPATH="$work:$PYTHONPATH"
python "$src/extra12.py"
python "$src/remember12.py"
python "$src/combine12.py"
python "$src/run12.py" edge 8 L,dyn,atomic,refit,group,both,V 7 8 12 6
python "$src/run12.py" vert 8 L,late,real,out,vr,V 5 6 4 7 2
python "$src/run12.py" virt 8 L,late,out,V 8
python "$src/run12.py" mechanism 8 L,dyn,first,refit,flat,passall,group,V 7 8 12 6
python "$src/run12.py" joint 8 L,group,glate,gvr,V 7 12 6 2 0 3
python "$src/run12.py" coarse 8 L,group,glate,V 8
python "$src/run12.py" cache 8 L,skipbase,late,skiplate,V 5 4 6 7
python "$src/paired.py" edge vert virt mechanism joint coarse cache
python "$src/counts12.py"
python "$src/metrics12.py"
python "$src/groupcounts.py"
python "$src/repeated12.py"
