#!/usr/bin/env bash
set -euo pipefail
cd /tmp
pg=/usr/lib/postgresql/17/bin
case "$1" in
    baseline) exec bash /pr/quickstart.sh /frozen "$pg" ;;
    matrix)
        python3 -m venv /tmp/test
        /tmp/test/bin/python -m pip --isolated install -q --disable-pip-version-check --no-cache-dir \
            --no-index --find-links /opt/wheels --only-binary=:all: -c /pr/requirements.constraints.txt \
            /frozen/aigov_py-0.4.0rc1-py3-none-any.whl
        /tmp/test/bin/python -m pip --no-cache-dir check >&2
        exec /tmp/test/bin/python -IB /review/experiment.py --pg-bin "$pg" --binary /frozen/aigov_audit ;;
    *) exit 64 ;;
esac
