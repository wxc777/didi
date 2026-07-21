#!/usr/bin/env bash
# Install all driver-assistant-skill packages to AI coding agents via d-skills.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
INSTALL_SKILL_DIR="$(basename "$(cd "${SCRIPT_DIR}/.." && pwd)")"

NPM_REGISTRY="http://npm.intra.xiaojukeji.com"
AGENTS_SKILLS_DIR="${HOME}/.agents/skills"
CURSOR_SKILLS_DIR="${HOME}/.cursor/skills"

DRY_RUN=false
ALL_AGENTS=false
AGENTS=()

usage() {
  cat <<'EOF'
Usage: install.sh [options]

Install all skills in this repo (except install-skills) via d-skills.

Options:
  --dry-run              Print actions without executing
  --agent <name>         Target agent (repeatable, comma-separated)
  --all-agents           Install to all supported agents (*)
  -h, --help             Show this help

Examples:
  bash install-skills/scripts/install.sh
  bash install-skills/scripts/install.sh --agent cursor
  bash install-skills/scripts/install.sh --agent claude-code --agent smartwork
  bash install-skills/scripts/install.sh --agent cursor,claude-code,codex
  bash install-skills/scripts/install.sh --all-agents

Common --agent values:
  cursor, claude-code, codex, smartwork, windsurf, github-copilot, gemini-cli
  See: d-skills add --help  or  SkillsHub docs for full list.
EOF
}

log() { printf '==> %s\n' "$*"; }
warn() { printf '!! %s\n' "$*" >&2; }

run() {
  if [[ "${DRY_RUN}" == true ]]; then
    printf '[dry-run] %s\n' "$*"
  else
    "$@"
  fi
}

add_agent() {
  local value part
  value="${1// /}"
  IFS=',' read -ra parts <<< "${value}"
  for part in "${parts[@]}"; do
    [[ -n "${part}" ]] || continue
    AGENTS+=("${part}")
  done
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run) DRY_RUN=true; shift ;;
    --all-agents) ALL_AGENTS=true; shift ;;
    --agent)
      [[ $# -ge 2 ]] || { warn "--agent requires a value"; exit 1; }
      add_agent "$2"
      shift 2
      ;;
    -h|--help) usage; exit 0 ;;
    *) warn "Unknown option: $1"; usage; exit 1 ;;
  esac
done

agent_selected() {
  local target="$1"
  [[ "${ALL_AGENTS}" == true ]] && return 0
  [[ ${#AGENTS[@]} -eq 0 ]] && return 1
  local agent
  for agent in "${AGENTS[@]}"; do
    [[ "${agent}" == "${target}" ]] && return 0
  done
  return 1
}

discover_skills() {
  local dir name
  for dir in "${REPO_ROOT}"/*; do
    [[ -d "${dir}" ]] || continue
    name="$(basename "${dir}")"
    [[ "${name}" == "${INSTALL_SKILL_DIR}" ]] && continue
    [[ -f "${dir}/SKILL.md" ]] || continue
    printf '%s\n' "${name}"
  done
}

ensure_node() {
  if ! command -v node >/dev/null 2>&1; then
    warn "Node.js not found. Install Node.js >= 18 first."
    exit 1
  fi
  local major
  major="$(node -p "process.versions.node.split('.')[0]")"
  if [[ "${major}" -lt 18 ]]; then
    warn "Node.js >= 18 required (current: $(node --version))"
    exit 1
  fi
}

ensure_d_skills() {
  if command -v d-skills >/dev/null 2>&1; then
    log "d-skills $(d-skills --version 2>/dev/null || echo unknown)"
    return
  fi

  log "d-skills not found; installing globally..."
  if ! command -v npm >/dev/null 2>&1; then
    warn "npm not found. Install Node.js/npm first."
    exit 1
  fi
  run npm install d-skills@latest --registry="${NPM_REGISTRY}" -g

  if ! command -v d-skills >/dev/null 2>&1; then
    export PATH="$(npm config get prefix)/bin:${PATH}"
  fi
  if ! command -v d-skills >/dev/null 2>&1; then
    warn "d-skills installed but not on PATH. Add $(npm config get prefix)/bin to PATH and retry."
    exit 1
  fi
}

build_d_skills_args() {
  D_SKILLS_ARGS=(-g -y)
  if [[ "${ALL_AGENTS}" == true ]]; then
    D_SKILLS_ARGS+=(-a '*')
    return
  fi
  if [[ ${#AGENTS[@]} -eq 0 ]]; then
    return
  fi
  local agent
  for agent in "${AGENTS[@]}"; do
    D_SKILLS_ARGS+=(-a "${agent}")
  done
}

install_skills() {
  local name
  build_d_skills_args

  log "Running d-skills add (per skill, excludes install-skills)..."
  while IFS= read -r name; do
    [[ -n "${name}" ]] || continue
    if [[ ${#D_SKILLS_ARGS[@]} -eq 2 ]]; then
      log "Installing ${name} (auto-detect agents)..."
      run d-skills add "${REPO_ROOT}/${name}" "${D_SKILLS_ARGS[@]}"
    else
      log "Installing ${name}..."
      run d-skills add "${REPO_ROOT}/${name}" "${D_SKILLS_ARGS[@]}"
    fi
  done
}

repair_cursor_links() {
  local name src dest
  agent_selected cursor || return 0

  mkdir -p "${CURSOR_SKILLS_DIR}"
  while IFS= read -r name; do
    [[ -n "${name}" ]] || continue
    src="${AGENTS_SKILLS_DIR}/${name}"
    dest="${CURSOR_SKILLS_DIR}/${name}"

    if [[ ! -f "${src}/SKILL.md" ]]; then
      warn "Skip Cursor link: ${src}/SKILL.md not found"
      continue
    fi

    log "Link Cursor skill: ${dest} -> ${src}"
    if [[ "${DRY_RUN}" == true ]]; then
      printf '[dry-run] ln -sf %s %s\n' "${src}" "${dest}"
    else
      ln -sf "${src}" "${dest}"
    fi
  done
}

verify_install() {
  local name failed=0
  while IFS= read -r name; do
    [[ -n "${name}" ]] || continue
    if [[ ! -f "${AGENTS_SKILLS_DIR}/${name}/SKILL.md" ]] \
      && [[ ! -f "${HOME}/.claude/skills/${name}/SKILL.md" ]] \
      && [[ ! -f "${HOME}/.SmartWork/skills/${name}/SKILL.md" ]]; then
      warn "Verify warning: ${name} not found in common global skill paths"
      failed=1
    fi
  done

  if agent_selected cursor; then
    while IFS= read -r name; do
      [[ -n "${name}" ]] || continue
      if [[ ! -f "${CURSOR_SKILLS_DIR}/${name}/SKILL.md" ]]; then
        warn "Verify failed (Cursor): ${CURSOR_SKILLS_DIR}/${name}/SKILL.md"
        failed=1
      fi
    done
  fi

  if [[ "${failed}" -ne 0 ]]; then
    exit 1
  fi
}

print_target_agents() {
  if [[ "${ALL_AGENTS}" == true ]]; then
    log "Target agents: * (all supported)"
  elif [[ ${#AGENTS[@]} -eq 0 ]]; then
    log "Target agents: auto-detect (d-skills chooses installed agents)"
  else
    log "Target agents: ${AGENTS[*]}"
  fi
}

main() {
  local skills
  skills="$(discover_skills)"

  if [[ -z "${skills}" ]]; then
    warn "No installable skills found under ${REPO_ROOT}"
    exit 1
  fi

  log "Repository: ${REPO_ROOT}"
  print_target_agents
  log "Skills to install:"
  printf '%s\n' "${skills}" | sed 's/^/  - /'

  ensure_node
  ensure_d_skills

  printf '%s\n' "${skills}" | install_skills

  if [[ "${ALL_AGENTS}" == true ]] || agent_selected cursor; then
    log "Repairing Cursor symlinks (if needed)..."
    printf '%s\n' "${skills}" | repair_cursor_links
  fi

  if [[ "${DRY_RUN}" == false ]]; then
    verify_install <<< "${skills}"
    log "Done. Installed skills:"
    printf '%s\n' "${skills}" | sed 's/^/  ✓ /'
    log "Restart your agent IDE or start a new chat to pick up changes."
  else
    log "Dry run complete."
  fi
}

main "$@"
