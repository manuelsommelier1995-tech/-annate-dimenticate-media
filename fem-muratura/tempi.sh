#!/bin/sh
# Misure in sequenza, a macchina scarica: sh tempi.sh > risultati/tempi.jsonl
for giro in 1 2; do
  for c in "splu 0 64" "pardiso 0 64" "albero 0 64" "albero 0 64 L"; do
    set -- $c
    python3 confronto.py pannello 128 $1 $2 $3 1.4 0.025 ${4:+0} 2>&1 | tail -1
    python3 confronto.py arco 16 $1 $2 $3 1 0.05 ${4:+0} 2>&1 | tail -1
  done
done
