#!/data/data/com.termux/files/usr/bin/bash
set -Eeuo pipefail
start_pushbridge() {
  local existing_url log_bytes tunnel_mode
  tunnel_mode="$(python - "$HOME/.config/pushbridge/config.json" <<'PY'
import json,sys
try: print(json.load(open(sys.argv[1],encoding="utf-8")).get("tunnel_mode","pending_registration"))
except Exception: print("pending_registration")
PY
)"
  if [[ "$tunnel_mode" != "stable" ]]; then
    say "Одноразово регистрирую SSH-ключ tunnl.gg для постоянного адреса..."
    pushbridge register || fail "Регистрация постоянного адреса не завершена. Повтори: pushbridge register"
  fi
  existing_url="$(python - "$HOME/.config/pushbridge/config.json" <<'PY'
import json,sys
try: print(json.load(open(sys.argv[1],encoding="utf-8")).get("tunnel_url") or "")
except Exception: print("")
PY
)"
  if [[ -n "$existing_url" ]] && curl -fsS --max-time 5 "$existing_url/health" >/dev/null 2>&1; then
    say "PushBridge уже работает: $existing_url"
    return 0
  fi
  if pushbridge status 2>/dev/null | grep -q "RUNNING"; then
    say "Перезапускаю не отвечающий туннель..."
    pushbridge stop || true
    sleep 2
  fi
  log_bytes="$(wc -c < "$HOME/.config/pushbridge/bridge.log" 2>/dev/null || echo 0)"
  say "Автоматически запускаю PushBridge и подключаю бесплатный туннель tunnl.gg..."
  pushbridge start || fail "Не удалось запустить PushBridge. Проверь pushbridge logs."
  for _ in $(seq 1 60); do
    if tail -c "+$((log_bytes + 1))" "$HOME/.config/pushbridge/bridge.log" 2>/dev/null | grep -q "Customer tunnel URL written"; then
      URL="$(python - "$HOME/.config/pushbridge/config.json" <<'PY'
import json,sys
try: print(json.load(open(sys.argv[1],encoding="utf-8")).get("tunnel_url") or "")
except Exception: print("")
PY
)"
      if [[ -n "$URL" ]]; then
        say "Туннель подключён: $URL"
        return 0
      fi
    fi
    sleep 1
  done
  say "Демон запущен, но адрес туннеля пока не получен. Последние строки лога:"
  tail -n 40 "$HOME/.config/pushbridge/bridge.log" 2>/dev/null || true
  fail "Туннель не подтвердил подключение за 60 секунд. Повторный запуск установщика безопасен; ключи и репозиторий сохраняются."
}
say() { printf '\n[PushBridge] %s\n' "$*"; }
fail() { say "ОШИБКА: $*"; exit 1; }
[[ -n "${PREFIX:-}" && "$PREFIX" == /data/data/com.termux/files/usr ]] || fail "Запусти установщик внутри официального Termux."
command -v apt >/dev/null 2>&1 || fail "Не найден apt. Нужен официальный Termux."
say "Проверяю Android и архитектуру..."
if command -v getprop >/dev/null 2>&1; then
  printf 'Android: %s\n' "$(getprop ro.build.version.release 2>/dev/null || echo unknown)"
  printf 'ABI: %s\n' "$(getprop ro.product.cpu.abi 2>/dev/null || uname -m)"
fi
# Do not run a full system upgrade on every installer rerun.
say "Обновляю список пакетов Termux..."
apt update || fail "apt update не удался. Проверь интернет/зеркало; при необходимости запусти termux-change-repo и выбери официальный Termux mirror."
say "Устанавливаю необходимые инструменты..."
apt install -y git python openssh curl gh || fail "Не удалось установить зависимости. PushBridge ещё не изменялся."
for bin in git python ssh curl gh; do command -v "$bin" >/dev/null 2>&1 || fail "После установки не найдено: $bin"; done
curl --version >/dev/null 2>&1 || fail "curl не запускается. Выполни восстановление Termux: apt update && apt install --reinstall curl libcurl openssl -y, затем повтори команду."
say "Проверяю доступ к GitHub..."
git ls-remote https://github.com/Romangold999/pushbridge-installer.git HEAD >/dev/null || fail "Git HTTPS не работает. Проверь сеть и пакеты Termux."
WORK_DIR="$(mktemp -d "${TMPDIR:-$PREFIX/tmp}/pushbridge-installer.XXXXXX")"
cleanup() { rm -rf "$WORK_DIR"; }
trap cleanup EXIT
say "Загружаю установщик..."
git clone --depth 1 https://github.com/Romangold999/pushbridge-installer.git "$WORK_DIR/repo" || fail "Не удалось загрузить репозиторий установщика."
export PYTHONPATH="$WORK_DIR/repo/src"
say "Проверяю авторизацию GitHub..."
if ! gh auth status --hostname github.com >/dev/null 2>&1; then
  python -m pushbridge_installer.cli auth || fail "Авторизация GitHub не завершена."
else
  say "GitHub CLI уже авторизован."
fi
python -m pushbridge_installer.cli whoami || fail "Не удалось подтвердить GitHub-аккаунт."
CONFIG="$HOME/.config/pushbridge/config.json"
if [[ -e "$CONFIG" ]]; then
  say "Найдена существующая установка. Новый GitHub-репозиторий создаваться НЕ будет."
  python "$WORK_DIR/repo/runtime/maintenance.py" repair --source "$WORK_DIR/repo/runtime" || fail "Автоматическое восстановление остановлено безопасно. Конфигурация и ключи не удалялись."
  say "Проверка после восстановления..."
  python "$WORK_DIR/repo/runtime/maintenance.py" check || fail "Проверка не пройдена. Ничего не удаляй вручную; пришли вывод."
  say "Существующий PushBridge проверен/восстановлен. Репозиторий и SSH-ключ сохранены."
  start_pushbridge
  exit 0
fi
if [[ -e "$HOME/.ssh/pushbridge_ed25519" || -e "$HOME/.ssh/pushbridge_ed25519.pub" ]]; then
  fail "Найдены SSH-ключи PushBridge без config.json. Установщик не будет создавать новый репозиторий или удалять ключи; сначала проверь резервные копии/состояние."
fi
printf '\nИмя нового публичного репозитория [pushbridge]: '
read -r REPO_NAME
REPO_NAME="${REPO_NAME:-pushbridge}"
[[ "$REPO_NAME" =~ ^[A-Za-z0-9._-]{1,100}$ ]] || fail "Недопустимое имя репозитория."
say "Создаю публичный репозиторий. Его содержимое будет видно всем."
python -m pushbridge_installer.cli create-repo --name "$REPO_NAME" || fail "Создание публичного репозитория не удалось."
OWNER="$(gh api user --jq .login)"
FULL_REPO="$OWNER/$REPO_NAME"
say "Проверяю и загружаю разрешённые runtime-файлы..."
python -m pushbridge_installer.cli provision --repo "$FULL_REPO" --source-root "$WORK_DIR/repo" || fail "Проверка безопасности или загрузка runtime завершилась ошибкой. Локальные ключи ещё не создавались."
say "Создаю локальную идентичность устройства..."
python "$WORK_DIR/repo/runtime/setup.py" --repo "$FULL_REPO" || fail "Локальная инициализация не завершилась. Публичный репозиторий сохранён; локальные файлы не удаляй до диагностики."
say "Проверяю новую установку..."
python "$WORK_DIR/repo/runtime/maintenance.py" check || fail "Проверка новой установки не пройдена. Данные и ключи сохранены для безопасного восстановления."
start_pushbridge
say "Установка завершена: https://github.com/$FULL_REPO"
say "Туннель использует постоянный адрес, привязанный к SSH-ключу устройства. Регистрация ключа выполнена один раз."
say "Проверка и обслуживание:"
printf '  pushbridge status\n  pushbridge logs\n  pushbridge stop\n  pushbridge-maintenance check\n  pushbridge-maintenance repair --source <папка-runtime>\n  pushbridge-maintenance uninstall\n'
say "Удаление по умолчанию сохраняет локальную резервную копию и НЕ удаляет GitHub-репозиторий."
