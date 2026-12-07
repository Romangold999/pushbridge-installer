#!/data/data/com.termux/files/usr/bin/bash
set -Eeuo pipefail

say() { printf '\n[PushBridge] %s\n' "$*"; }
fail() { say "ОШИБКА: $*"; exit 1; }

# This bootstrap is specifically for Termux on Android.
[[ -n "${PREFIX:-}" && "$PREFIX" == /data/data/com.termux/files/usr ]] ||
  fail "Запусти этот установщик внутри приложения Termux."
command -v pkg >/dev/null 2>&1 || fail "Не найден pkg — это не полноценная среда Termux."

say "Проверяю Android и архитектуру..."
if command -v getprop >/dev/null 2>&1; then
  printf 'Android: %s\n' "$(getprop ro.build.version.release 2>/dev/null || echo unknown)"
  printf 'ABI: %s\n' "$(getprop ro.product.cpu.abi 2>/dev/null || uname -m)"
fi

say "Обновляю список пакетов Termux..."
pkg update -y || fail "pkg update завершился ошибкой. Исправь репозитории Termux и повтори запуск."

say "Устанавливаю системные зависимости (включая GitHub CLI)..."
pkg install -y git python openssh curl gh ||
  fail "Не удалось установить зависимости. Ничего из работающего PushBridge не останавливалось."

for bin in git python ssh curl gh; do
  command -v "$bin" >/dev/null 2>&1 || fail "После установки не найдено: $bin"
done

WORK_DIR="$(mktemp -d "${TMPDIR:-$PREFIX/tmp}/pushbridge-installer.XXXXXX")"
cleanup() { rm -rf "$WORK_DIR"; }
trap cleanup EXIT

say "Загружаю публичный установщик..."
git clone --depth 1 https://github.com/Romangold999/pushbridge-installer.git "$WORK_DIR/repo" ||
  fail "Не удалось загрузить репозиторий установщика."

export PYTHONPATH="$WORK_DIR/repo/src"
say "Проверяю авторизацию GitHub..."
if ! gh auth status --hostname github.com >/dev/null 2>&1; then
  python -m pushbridge_installer.cli auth || fail "Авторизация GitHub не завершена."
else
  say "GitHub CLI уже авторизован."
fi

python -m pushbridge_installer.cli whoami || fail "Не удалось подтвердить GitHub-аккаунт."

printf '\nИмя нового публичного репозитория [pushbridge]: '
read -r REPO_NAME
REPO_NAME="${REPO_NAME:-pushbridge}"

say "Создаю публичный репозиторий. Его содержимое будет видно всем."
python -m pushbridge_installer.cli create-repo --name "$REPO_NAME" ||
  fail "Создание публичного репозитория не удалось."

OWNER="$(gh api user --jq .login)"
FULL_REPO="$OWNER/$REPO_NAME"

say "Проверяю и загружаю только разрешённые runtime-файлы..."
python -m pushbridge_installer.cli provision --repo "$FULL_REPO" --source-root "$WORK_DIR/repo" ||
  fail "Проверка безопасности или загрузка runtime завершилась ошибкой."

say "Создаю отдельную локальную идентичность устройства и SSH-ключ..."
python "$WORK_DIR/repo/runtime/setup.py" --repo "$FULL_REPO" ||
  fail "Локальная инициализация устройства не завершилась."

say "Код загружен в публичный репозиторий: https://github.com/$FULL_REPO"
say "Следующий отдельный шаг — регистрация нового SSH-ключа на tunnl.gg:"
printf 'ssh -tt -i "$HOME/.ssh/pushbridge_ed25519" -o IdentitiesOnly=yes -o UserKnownHostsFile="$HOME/.config/pushbridge/known_hosts" -o StrictHostKeyChecking=yes link@proxy.tunnl.gg\\n'
say "После регистрации запусти daemon командой:"
printf 'mkdir -p "$HOME/.config/pushbridge" && nohup python "$HOME/.local/share/pushbridge/bridge.py" >> "$HOME/.config/pushbridge/bridge.log" 2>&1 </dev/null &\\n'
say "Полная сквозная проверка OIDC и туннеля ещё должна пройти на отдельном тестовом устройстве."
