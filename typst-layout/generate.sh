#!/usr/bin/env bash
set -euo pipefail

layout_dir="$(cd "$(dirname "$0")" && pwd)"
project_dir="$(dirname "$layout_dir")"
output_name="agent-times-typst.pdf"
issue="/app/typst-layout/example.json"
layout_args=()
collector_args=()
collect=false
custom_issue=false

while [[ "$#" -gt 0 ]]; do
  case "$1" in
    --name|--issue)
      if [[ "$#" -lt 2 || -z "$2" || "$2" == --* ]]; then
        echo "После $1 укажи значение." >&2
        exit 2
      fi
      if [[ "$1" == --name ]]; then output_name="$2"; else issue="$2"; custom_issue=true; fi
      shift 2
      ;;
    --collect) collect=true; shift ;;
    --pipeline-issue) layout_args+=("$1"); shift ;;
    --days|--max-fetched|--max-items|--min-score|--section-targets)
      if [[ "$#" -lt 2 || -z "$2" || "$2" == --* ]]; then
        echo "После $1 укажи значение." >&2
        exit 2
      fi
      collector_args+=("$1" "$2")
      shift 2
      ;;
    --max-pages|--seconds)
      if [[ "$#" -lt 2 || -z "$2" || "$2" == --* ]]; then
        echo "После $1 укажи значение." >&2
        exit 2
      fi
      layout_args+=("$1" "$2")
      shift 2
      ;;
    *) echo "Неизвестный параметр: $1" >&2; exit 2 ;;
  esac
done
if $collect && $custom_issue; then
  echo '--collect нельзя сочетать с --issue.' >&2
  exit 2
fi
if ! $collect && [[ "${#collector_args[@]}" -gt 0 ]]; then
  echo 'Параметры сбора требуют --collect.' >&2
  exit 2
fi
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

export LOCAL_UID="$(id -u)" LOCAL_GID="$(id -g)"
mkdir -p "$layout_dir/build/docker"
if $collect; then
  docker image inspect newsletter-newsletter:latest >/dev/null
fi
docker compose -f "$layout_dir/compose.yaml" build --pull=false render
if $collect; then
  mkdir -p "$layout_dir/build/collection"
  echo 'Сбор статей и редакционная подготовка...'
  if ! docker compose -f "$project_dir/docker-compose.yml" run --rm -T --no-deps \
    -v "$project_dir/pipeline:/app/pipeline:ro" \
    -v "$project_dir/config:/app/config:ro" \
    -v "$layout_dir/build/collection:/app/output/issues/typst-auto" \
    newsletter python -m pipeline.main run-once \
    --max-fetched 30 --max-items 15 --min-score 55 \
    ${collector_args[@]+"${collector_args[@]}"} \
    --output /app/output/issues/typst-auto \
    > "$layout_dir/build/collection/collection.log" 2>&1; then
    tail -n 30 "$layout_dir/build/collection/collection.log" >&2
    exit 1
  fi
  issue="/input/build/collection/latest.json"
  layout_args+=(--pipeline-issue)
fi
echo 'Измерение Typst, оптимизация CP-SAT и проверка итогового PDF...'
docker compose -f "$layout_dir/compose.yaml" run --rm -T --no-deps render \
  "$issue" --output /output ${layout_args[@]+"${layout_args[@]}"}
mkdir -p "$project_dir/output/pdf"
cp "$layout_dir/build/docker/newspaper.pdf" "$project_dir/output/pdf/$output_name"
echo "PDF: $project_dir/output/pdf/$output_name"
