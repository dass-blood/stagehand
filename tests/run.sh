#!/bin/sh
# Builds everything and runs every test. Needs blood 0.0.25 on PATH. Without sh, run the two blood commands yourself.
cd "$(dirname "$0")/.." || exit 1
blood pkg fetch || exit 1
exec blood run stagehand.e2e.main -- "$@"
