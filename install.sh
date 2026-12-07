#!/data/data/com.termux/files/usr/bin/bash
set -Eeuo pipefail

say() { printf '\n[PushBridge] %s\n' "$*"; }
fail() { say "ОШИБКА: $*"; exit 1; }

# This bootstrap is specifically for Termux on Android.
[[ -n "${PREFIX:-}" && "$PREFIX" == /data/data/com.termux/files/usr ]] ||
  fail "Запусти этот установщик внутри приложения Termux."
command -v apt >/dev/null 2>&1 || fail "Не найден apt — установи официальную версию Termux."
command -v git >/dev/null 2>&1 || true

say "Проверяю Android и архитектуру..."
if command -v getprop >/dev/null 2>&1; then
  printf 'Android: %s\n' "$(getprop ro.build.version.release 2>/dev/null || echo unknown)"
  printf 'ABI: %s\n' "$(getprop ro.product.cpu.abi 2>/dev/null || uname -m)"
fi

# IMPORTANT: Do not call pkg before repairing the base package set.
# Termux's pkg wrapper uses curl for mirror checks. If curl/libcurl/OpenSSL
# are out of sync, pkg itself cannot start. apt does not depend on curl.
say "Обновляю весь базовый набор Termux через apt (без pkg/curl)..."
if ! apt update; then
  fail "apt update не удался. Проверь интернет и источники пакетов Termux. Если проблема с зеркалом, запусти termux-change-repo, выбери официальный Termux mirror и повтори установку."
fi
if ! apt full-upgrade -y; then
  fail "apt full-upgrade не завершился. Не запускай pkg upgrade; пришли полный текст ошибки."
fi

say "Проверяю восстановление HTTPS-библиотек..."
if ! curl --version >/dev/null 2>&1; then
  say "curl всё ещё не запускается после полного обновления; пробую переустановить сетевые пакеты..."
  apt install --reinstall -y curl libcurl openssl || fail "Не удалось восстановить curl/libcurl/OpenSSL через apt."
fi
curl --version >/dev/null 2>&1 || fail "curl по-прежнему не запускается. Остановился до изменения PushBridge."

say "Устанавливаю системные зависимости через apt..."
apt install -y git python openssh curl gh ||
  fail "Не удалось установить зависимости через apt. Рабочие данные PushBridge не изменялись."

for bin in git python ssh curl gh; do
  command -v "$bin" >/dev/null 2>&1 || fail "После установки не найдено: $bin"
done

say "Проверяю HTTPS GitHub до загрузки..."
git ls-remote https://github.com/Romangold999/pushbridge-installer.git HEAD >/dev/null ||
  fail "Git HTTPS пока не работает. Проверь пакеты Termux и повтори запуск."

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
say "Локальный launcher установлен: pushbridge"
say "Сначала зарегистрируй отдельный SSH-ключ на tunnl.gg:"
printf 'pushbridge register\\n'
say "Заверши регистрацию в браузере по инструкции tunnl.gg, затем запусти сервис:"
printf 'pushbridge start\\n'
say "Управление сервисом:"
printf 'pushbridge status  — состояние и URL туннеля\\npushbridge logs    — журнал\\npushbridge stop    — остановка\\n'
say "Сквозную проверку GitHub Actions → OIDC → tunnl.gg → Termux выполняют отдельно перед публичным релизом."
