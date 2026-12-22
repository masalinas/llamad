#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"

SERVER_DIR="${SERVER_DIR:-${WORKSPACE_ROOT}/llamad-server}"
PORTAL_DIR="${PORTAL_DIR:-${WORKSPACE_ROOT}/llamad-portal}"
DOCKERHUB_NAMESPACE="${DOCKERHUB_NAMESPACE:-}"
LLAMA_CPP_REF="${LLAMA_CPP_REF:-b13608}"
VERSION_TAG="${VERSION_TAG:-}"
CUDA_VARIANTS="${CUDA_VARIANTS:-cuda12.8,cuda12.4}"

BUILD_SERVER=1
BUILD_PORTAL=1
PUSH_IMAGES=1

usage() {
  cat <<EOF
Usage: $(basename "$0") [options]

Build and publish llamad-server and llamad-portal Docker images to Docker Hub.

Options:
  -n, --namespace <user>     Docker Hub username/org (or set DOCKERHUB_NAMESPACE)
  -v, --version <ver>        Optional version tag (e.g. 0.1.0)
      --llama-ref <ref>      Pinned llama.cpp git tag/SHA (default: ${LLAMA_CPP_REF})
      --cuda-variants <list> Comma-separated server variants: cuda12.8, cuda12.4, or auto (default: ${CUDA_VARIANTS})
      --auto                 Auto-detect host CUDA version & GPU Compute Capability via nvidia-smi
      --server-only          Build/push only llamad-server
      --portal-only          Build/push only llamad-portal
      --no-push              Build images locally without pushing to Docker Hub
  -h, --help                 Show this help message

Examples:
  DOCKERHUB_NAMESPACE=myuser ./publish.sh
  ./publish.sh --namespace myuser --auto --no-push
  ./publish.sh --namespace myuser --version 0.1.0 --cuda-variants cuda12.8
  ./publish.sh --namespace myuser --portal-only --no-push
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    -n|--namespace)
      DOCKERHUB_NAMESPACE="${2:?missing value for $1}"
      shift 2
      ;;
    -v|--version)
      VERSION_TAG="${2:?missing value for $1}"
      shift 2
      ;;
    --llama-ref)
      LLAMA_CPP_REF="${2:?missing value for $1}"
      shift 2
      ;;
    --cuda-variants)
      CUDA_VARIANTS="${2:?missing value for $1}"
      shift 2
      ;;
    --auto)
      CUDA_VARIANTS="auto"
      shift
      ;;
    --server-only)
      BUILD_SERVER=1
      BUILD_PORTAL=0
      shift
      ;;
    --portal-only)
      BUILD_SERVER=0
      BUILD_PORTAL=1
      shift
      ;;
    --no-push)
      PUSH_IMAGES=0
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

if [[ -z "${DOCKERHUB_NAMESPACE}" ]]; then
  echo "Error: DOCKERHUB_NAMESPACE is required (pass --namespace <user> or export DOCKERHUB_NAMESPACE)." >&2
  exit 1
fi

build_and_push_server_variant() {
  local variant="$1"
  local cuda_version=""
  local cuda_archs=""
  local is_latest=0

  case "${variant}" in
    cuda12.8)
      cuda_version="12.8.1"
      cuda_archs="75;80;86;89;90;120"
      is_latest=1
      ;;
    cuda12.4)
      cuda_version="12.4.1"
      cuda_archs="75;80;86;89;90"
      is_latest=0
      ;;
    auto)
      local host_cuda=""
      if command -v nvidia-smi >/dev/null 2>&1; then
        host_cuda="$(nvidia-smi | grep -oP 'CUDA Version: \K[0-9]+\.[0-9]+' | head -n1 || true)"
      fi
      host_cuda="${host_cuda:-12.8}"
      local cuda_major="${host_cuda%%.*}"
      local cuda_minor="${host_cuda#*.}"
      local wide_archs=""

      if [[ "${cuda_major}" -ge 13 ]] || { [[ "${cuda_major}" -eq 12 ]] && [[ "${cuda_minor}" -ge 8 ]]; }; then
        cuda_version="12.8.1"
        wide_archs="75;80;86;89;90;120"
        variant="cuda12.8"
      elif [[ "${cuda_major}" -eq 12 ]] && [[ "${cuda_minor}" -ge 6 ]]; then
        cuda_version="12.6.3"
        wide_archs="75;80;86;89;90"
        variant="cuda12.6"
      elif [[ "${cuda_major}" -eq 12 ]]; then
        cuda_version="12.4.1"
        wide_archs="75;80;86;89;90"
        variant="cuda12.4"
      else
        cuda_version="11.8.0"
        wide_archs="75;80;86;89"
        variant="cuda11.8"
      fi

      local detected_archs=""
      if command -v nvidia-smi >/dev/null 2>&1; then
        detected_archs="$(nvidia-smi --query-gpu=compute_cap --format=csv,noheader 2>/dev/null | tr -d '.' | tr -d ' ' | sort -u | paste -sd ';' - || true)"
      fi
      cuda_archs="${detected_archs:-${wide_archs}}"
      is_latest=1
      echo "==> Auto-detected host CUDA ${host_cuda} -> base ${cuda_version}, archs ${cuda_archs}"
      ;;
    *)
      echo "Error: unsupported CUDA variant '${variant}' (expected cuda12.8, cuda12.4, or auto)." >&2
      exit 1
      ;;
  esac

  local image="${DOCKERHUB_NAMESPACE}/llamad-server"
  local tags=("${image}:${variant}")
  if [[ "${is_latest}" -eq 1 ]]; then
    tags+=("${image}:latest")
  fi
  if [[ -n "${VERSION_TAG}" ]]; then
    tags+=("${image}:${VERSION_TAG}-${variant}")
    if [[ "${is_latest}" -eq 1 ]]; then
      tags+=("${image}:${VERSION_TAG}")
    fi
  fi

  local tag_args=()
  for t in "${tags[@]}"; do
    tag_args+=(-t "${t}")
  done

  echo "==> Building ${image} (${variant}, CUDA ${cuda_version}, LLAMA_CPP_REF=${LLAMA_CPP_REF})"
  docker build \
    --build-arg "CUDA_VERSION=${cuda_version}" \
    --build-arg "CUDA_ARCHS=${cuda_archs}" \
    --build-arg "LLAMA_CPP_REF=${LLAMA_CPP_REF}" \
    "${tag_args[@]}" \
    "${SERVER_DIR}"

  if [[ "${PUSH_IMAGES}" -eq 1 ]]; then
    for t in "${tags[@]}"; do
      echo "==> Pushing ${t}"
      docker push "${t}"
    done
  fi
}

build_and_push_portal() {
  local image="${DOCKERHUB_NAMESPACE}/llamad-portal"
  local tags=("${image}:latest")
  if [[ -n "${VERSION_TAG}" ]]; then
    tags+=("${image}:${VERSION_TAG}")
  fi

  local tag_args=()
  for t in "${tags[@]}"; do
    tag_args+=(-t "${t}")
  done

  echo "==> Building ${image}"
  docker build "${tag_args[@]}" "${PORTAL_DIR}"

  if [[ "${PUSH_IMAGES}" -eq 1 ]]; then
    for t in "${tags[@]}"; do
      echo "==> Pushing ${t}"
      docker push "${t}"
    done
  fi
}

if [[ "${BUILD_SERVER}" -eq 1 ]]; then
  IFS=',' read -r -a variant_list <<< "${CUDA_VARIANTS}"
  for variant in "${variant_list[@]}"; do
    variant="${variant// /}"
    [[ -n "${variant}" ]] && build_and_push_server_variant "${variant}"
  done
fi

if [[ "${BUILD_PORTAL}" -eq 1 ]]; then
  build_and_push_portal
fi

echo "==> Done."
