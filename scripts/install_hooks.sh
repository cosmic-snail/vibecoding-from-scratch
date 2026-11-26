#!/usr/bin/env bash
# 安装本地 Git pre-commit 钩子，在每次提交前自动执行三层文档看护门禁

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
HOOK_PATH="${REPO_ROOT}/.git/hooks/pre-commit"

if [[ ! -d "${REPO_ROOT}/.git" ]]; then
    echo "✗ 当前目录不是 Git 仓库，请先执行 git init。" >&2
    exit 1
fi

cat > "${HOOK_PATH}" << 'EOF'
#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(git rev-parse --show-toplevel)"
if command -v python3 >/dev/null 2>&1; then
    PYTHON_BIN="python3"
else
    PYTHON_BIN="/usr/bin/python3"
fi
"${PYTHON_BIN}" "${REPO_ROOT}/scripts/check_docs.py"
EOF

chmod +x "${HOOK_PATH}"
chmod +x "${REPO_ROOT}/scripts/check_docs.py"
echo "✓ 已安装本地 Git pre-commit 钩子: ${HOOK_PATH}"
