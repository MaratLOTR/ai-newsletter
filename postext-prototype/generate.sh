#!/usr/bin/env bash
set -euo pipefail

prototype_dir="$(cd "$(dirname "$0")" && pwd)"
project_dir="$(dirname "$prototype_dir")"
output_name="agent-times-auto.pdf"
render_only=false
collector_args=()

while [[ "$#" -gt 0 ]]; do
  case "$1" in
    --name)
      if [[ "$#" -lt 2 || -z "$2" || "$2" == --* ]]; then
        echo 'После --name укажи имя PDF-файла.' >&2
        exit 2
      fi
      output_name="$2"
      shift 2
      ;;
    --render-only) render_only=true; shift ;;
    *) collector_args+=("$1"); shift ;;
  esac
done
case "$output_name" in
  ''|.*|-*|*/*|*\\*|*$'\n'*|*$'\r'*|*$'\t'*)
    echo '--name принимает только имя файла, без пути.' >&2
    exit 2
    ;;
esac
case "$output_name" in
  *.[pP][dD][fF]) ;;
  *) output_name="$output_name.pdf" ;;
esac
if $render_only && [[ "${#collector_args[@]}" -gt 0 ]]; then
  echo 'Параметры сбора нельзя сочетать с --render-only.' >&2
  exit 2
fi
mkdir -p "$prototype_dir/output"

if ! $render_only; then
  # Use the already installed collector image; never install its dependencies here.
  docker image inspect newsletter-newsletter:latest >/dev/null
  echo 'Сбор и редакционная подготовка новых материалов...'
  if ! docker compose -f "$project_dir/docker-compose.yml" run --rm -T --no-deps \
    -v "$project_dir/pipeline:/app/pipeline:ro" \
    -v "$project_dir/config:/app/config:ro" \
    newsletter python -m pipeline.main run-once \
    --max-fetched 30 --max-items 15 --min-score 55 ${collector_args[@]+"${collector_args[@]}"} \
    --output /app/output/issues/postext-auto \
    > "$prototype_dir/output/collection.log" 2>&1; then
    tail -n 30 "$prototype_dir/output/collection.log" >&2
    exit 1
  fi
fi

docker compose -f "$prototype_dir/compose.yaml" build --pull=false render
docker compose -f "$prototype_dir/compose.yaml" run --rm -T --no-deps render-auto
mkdir -p "$project_dir/output/pdf"
cp "$prototype_dir/output/agent-times-auto.pdf" "$project_dir/output/pdf/$output_name"
echo "PDF: $project_dir/output/pdf/$output_name"
