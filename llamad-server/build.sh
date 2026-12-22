#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

IMAGE_TAG="${IMAGE_TAG:-llamad-server:latest}"
LLAMA_CPP_REF="${LLAMA_CPP_REF:-b13608}"
USE_PORTABLE_ARCHS=0

usage() {
  cat <<EOF
Usage: $(basename "$0") [options]

Auto-detect host NVIDIA CUDA driver and GPU Compute Capability via nvidia-smi
and build the self-contained llamad-server Docker image without manual build args.

Options:
  -t, --tag <name:tag>   Output image tag (default: ${IMAGE_TAG})
      --llama-ref <ref>  Pinned llama.cpp git tag/SHA (default: ${LLAMA_CPP_REF})
      --portable         Compile wide multi-GPU CUDA_ARCHS instead of only local GPU(s)
  -h, --help             Show this help message
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    -t|--tag)
      IMAGE_TAG="${2:?missing value for $1}"
      shift 2
      ;;
    --llama-ref)
      LLAMA_CPP_REF="${2:?missing value for $1}"
      shift 2
      ;;
    --portable)
      USE_PORTABLE_ARCHS=1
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

# 1. Detect max CUDA version supported by host driver
HOST_CUDA=""
if command -v nvidia-smi >/dev/null 2>&1; then
  HOST_CUDA="$(nvidia-smi | grep -oP 'CUDA Version: \K[0-9]+\.[0-9]+' | head -n1 || true)"
fi
HOST_CUDA="${HOST_CUDA:-12.8}"
CUDA_MAJOR="${HOST_CUDA%%.*}"
CUDA_MINOR="${HOST_CUDA#*.}"

if [[ "${CUDA_MAJOR}" -ge 13 ]] || { [[ "${CUDA_MAJOR}" -eq 12 ]] && [[ "${CUDA_MINOR}" -ge 8 ]]; }; then
  BASE_TAG="12.8.1"
  WIDE_ARCHS="75;80;86;89;90;120"
elif [[ "${CUDA_MAJOR}" -eq 12 ]] && [[ "${CUDA_MINOR}" -ge 6 ]]; then
  BASE_TAG="12.6.3"
  WIDE_ARCHS="75;80;86;89;90"
elif [[ "${CUDA_MAJOR}" -eq 12 ]]; then
  BASE_TAG="12.4.1"
  WIDE_ARCHS="75;80;86;89;90"
else
  BASE_TAG="11.8.0"
  WIDE_ARCHS="75;80;86;89"
fi

# 2. Detect Compute Capability of local GPU(s) (e.g. "12.0" -> "120", "8.9" -> "89")
DETECTED_ARCHS=""
if [[ "${USE_PORTABLE_ARCHS}" -eq 0 ]] && command -v nvidia-smi >/dev/null 2>&1; then
  DETECTED_ARCHS="$(nvidia-smi --query-gpu=compute_cap --format=csv,noheader 2>/dev/null | tr -d '.' | tr -d ' ' | sort -u | paste -sd ';' - || true)"
fi

ARCHS="${DETECTED_ARCHS:-${WIDE_ARCHS}}"

echo "Host driver supports up to CUDA ${HOST_CUDA} -> using CUDA base ${BASE_TAG}"
echo "CUDA architectures to compile: ${ARCHS}"
echo "llama.cpp ref: ${LLAMA_CPP_REF} | image: ${IMAGE_TAG}"

docker build \
  --build-arg "CUDA_VERSION=${BASE_TAG}" \
  --build-arg "CUDA_ARCHS=${ARCHS}" \
  --build-arg "LLAMA_CPP_REF=${LLAMA_CPP_REF}" \
  -t "${IMAGE_TAG}" \
  "${SCRIPT_DIR}"
