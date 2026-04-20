#!/usr/bin/env bash
# fetch_models.sh — idempotently download ONNX model exports for Layer 5 scorer.
#
# Downloads the following from Hugging Face into backend/models/:
#   - BAAI/bge-reranker-v2-m3   (ONNX cross-encoder for relevance scoring)
#   - BAAI/bge-small-en-v1.5    (ONNX embedding model for embed cache)
#
# Skips any file that already exists. Safe to re-run.
#
# Usage:
#   bash scripts/fetch_models.sh
#
# Env overrides:
#   MENTOROS_MODELS_DIR   Target directory (default: backend/models)
#   HF_ENDPOINT           Hugging Face host (default: https://huggingface.co)

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

MODELS_DIR="${MENTOROS_MODELS_DIR:-${REPO_ROOT}/backend/models}"
HF_ENDPOINT="${HF_ENDPOINT:-https://huggingface.co}"

RERANKER_REPO="BAAI/bge-reranker-v2-m3"
RERANKER_DIR="${MODELS_DIR}/bge-reranker-v2-m3"
RERANKER_FILES=(
    "onnx/model.onnx"
    "tokenizer.json"
    "tokenizer_config.json"
    "special_tokens_map.json"
    "config.json"
    "sentencepiece.bpe.model"
)

EMBED_REPO="BAAI/bge-small-en-v1.5"
EMBED_DIR="${MODELS_DIR}/bge-small-en-v1.5"
EMBED_FILES=(
    "onnx/model.onnx"
    "tokenizer.json"
    "tokenizer_config.json"
    "special_tokens_map.json"
    "config.json"
    "vocab.txt"
)

log() {
    printf "[fetch-models] %s\n" "$*"
}

have_cmd() {
    command -v "$1" >/dev/null 2>&1
}

download_file() {
    # download_file <repo> <relative-path> <target-dir>
    local repo="$1"
    local rel="$2"
    local dest_dir="$3"
    local dest_path="${dest_dir}/${rel}"

    if [[ -f "${dest_path}" ]]; then
        log "skip (exists): ${repo}/${rel}"
        return 0
    fi

    mkdir -p "$(dirname "${dest_path}")"
    local url="${HF_ENDPOINT}/${repo}/resolve/main/${rel}"
    log "download: ${repo}/${rel}"

    if have_cmd curl; then
        # -f: fail on HTTP errors; -L: follow redirects; --retry: transient errors.
        if ! curl -fL --retry 3 --retry-delay 2 -o "${dest_path}.tmp" "${url}"; then
            rm -f "${dest_path}.tmp"
            log "WARN: failed to download ${url} — leaving placeholder absent"
            return 1
        fi
        mv "${dest_path}.tmp" "${dest_path}"
    elif have_cmd wget; then
        if ! wget -q -O "${dest_path}.tmp" "${url}"; then
            rm -f "${dest_path}.tmp"
            log "WARN: failed to download ${url} — leaving placeholder absent"
            return 1
        fi
        mv "${dest_path}.tmp" "${dest_path}"
    else
        log "ERROR: neither curl nor wget is available"
        return 2
    fi
}

fetch_repo() {
    # fetch_repo <repo> <dest-dir> <files...>
    local repo="$1"
    local dest_dir="$2"
    shift 2

    log "target: ${repo} -> ${dest_dir}"
    mkdir -p "${dest_dir}"

    # Prefer huggingface-cli when present and authenticated — it handles LFS cleanly.
    if have_cmd huggingface-cli; then
        local need_any=0
        for rel in "$@"; do
            if [[ ! -f "${dest_dir}/${rel}" ]]; then
                need_any=1
                break
            fi
        done
        if [[ "${need_any}" -eq 0 ]]; then
            log "skip (all files present): ${repo}"
            return 0
        fi
        log "using huggingface-cli for ${repo}"
        # --local-dir-use-symlinks False ensures real files, not cache symlinks.
        if huggingface-cli download "${repo}" "$@" \
            --local-dir "${dest_dir}" \
            --local-dir-use-symlinks False >/dev/null; then
            return 0
        fi
        log "huggingface-cli download failed; falling back to direct HTTP"
    fi

    local rc=0
    for rel in "$@"; do
        download_file "${repo}" "${rel}" "${dest_dir}" || rc=$?
    done
    return "${rc}"
}

main() {
    log "models dir: ${MODELS_DIR}"
    mkdir -p "${MODELS_DIR}"

    fetch_repo "${RERANKER_REPO}" "${RERANKER_DIR}" "${RERANKER_FILES[@]}" || true
    fetch_repo "${EMBED_REPO}" "${EMBED_DIR}" "${EMBED_FILES[@]}" || true

    log "done. Set MENTOROS_RERANKER_PATH=${RERANKER_DIR}/onnx/model.onnx"
    log "       MENTOROS_EMBED_MODEL_PATH=${EMBED_DIR}/onnx/model.onnx"
}

main "$@"
