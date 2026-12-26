#!/usr/bin/env bash
# Runs the CI tests (job `testes` in .github/workflows/imagem.yml) on your machine. Keep both in sync.
# The database is a throwaway container, so the development one is never touched.
# Left to CI: building the Docker image (job `imagem`, main only).
set -euo pipefail
cd "$(dirname "$0")/.."

# Same versions as CI: Node 22 (from nvm, when present) and Python 3.12.
node22=$(ls -d "${NVM_DIR:-$HOME/.nvm}"/versions/node/v22.*/bin 2>/dev/null | sort -V | tail -1 || true)
export PATH="${node22:+$node22:}$PATH" UV_PYTHON=3.12
image=$(sed -n 's/^ *image: *\(postgres:[^ ]*\).*/\1/p' .github/workflows/imagem.yml)
out=$(mktemp -d)
db=$(docker run -d --rm -e POSTGRES_DB=north_test -e POSTGRES_USER=north_test -e POSTGRES_PASSWORD=north-test \
  -p 127.0.0.1::5432 "$image")
trap 'docker rm -fv "$db" >/dev/null 2>&1 || true; rm -rf "$out"' EXIT
port=$(docker port "$db" 5432/tcp | head -1 | sed 's/.*://')
export NORTH_TEST_DATABASE_URL="postgresql+psycopg://north_test:north-test@localhost:$port/north_test"

# -h localhost: the image first starts without network to initialize itself, then restarts.
ready() { docker exec "$db" pg_isready -q -h localhost -U north_test -d north_test; }
for _ in $(seq 120); do ready && break; sleep 0.5; done
ready || { echo "The database did not start." >&2; exit 1; }  # otherwise the tests would skip in silence

backend() { cd backend && uv sync --frozen && uv run ruff check . && uv run pytest; }
schema() { uv run --with jsonschema==4.26.0 python -I schema/validate.py; }
web() { cd web && npm ci --no-audit --no-fund && npm run test -- --run && npm run build; }

declare -A job
for t in backend schema web; do "$t" >"$out/$t" 2>&1 & job[$t]=$!; done
failed=0
for t in backend schema web; do
  if wait "${job[$t]}"; then echo "ok      $t: $(grep -E 'passed' "$out/$t" | tail -1)"
  else failed=1; echo "FAILED  $t"; tail -60 "$out/$t"; fi
done
exit "$failed"
