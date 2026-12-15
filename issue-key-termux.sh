#!/data/data/com.termux/files/usr/bin/bash
# ── Fluxion: выпуск лицензионного ключа с телефона (Termux) ──────────────
# Разместите файлы так (каталог fluxion можно назвать иначе, путь задаётся
# переменной FLUXION_HOME ниже):
#   ~/fluxion/licensing/…            — папка licensing из репозитория
#   ~/fluxion/keys/private.pem       — приватный ключ (только у владельца)
# Первый запуск: pkg install python && pip install cryptography
set -euo pipefail

FLUXION_HOME="${FLUXION_HOME:-$HOME/fluxion}"

ok=0
while [ "$ok" -eq 0 ]; do
    printf 'Email клиента: '
    read -r EMAIL
    case "$EMAIL" in
        *@*) ok=1 ;;
        *) echo "Email должен содержать @. Попробуйте снова." ;;
    esac
done

ok=0
while [ "$ok" -eq 0 ]; do
    echo "Срок действия:"
    echo "  1  - 1 месяц"
    echo "  3  - 3 месяца"
    echo "  12 - 1 год"
    echo "  0  - бессрочный"
    printf 'Выбор [1/3/12/0]: '
    read -r TERM
    case "$TERM" in
        1|3|12|0) ok=1 ;;
        *) echo "Введите 1, 3, 12 или 0." ;;
    esac
done

ok=0
while [ "$ok" -eq 0 ]; do
    printf 'Код устройства клиента (обязательно): '
    read -r DEVICE
    case "$DEVICE" in
        *[!\ ]*) ok=1 ;;
        *) echo "Код устройства обязателен: выпуск без привязки отключён."
           echo "Клиент присылает его из окна лицензии Fluxion"
           echo "(«Код устройства» - «Копировать») или командой:"
           echo "python -m licensing.fingerprint" ;;
    esac
done

case "$TERM" in
    1)  EXPIRE_ARGS="--months 1" ;;
    3)  EXPIRE_ARGS="--months 3" ;;
    12) EXPIRE_ARGS="--years 1" ;;
    0)  EXPIRE_ARGS="" ;;
esac

cd "$FLUXION_HOME"

if ! [ -f "keys/private.pem" ]; then
    echo "Приватный ключ не найден: $FLUXION_HOME/keys/private.pem"
    exit 1
fi

STAMP="$(date +%Y%m%d-%H%M%S)"
SAFE_EMAIL="$(printf '%s' "$EMAIL" | sed -e 's/@/at/g' -e 's/\./-/g')"
OUTFILE="keys/issued/$SAFE_EMAIL-$STAMP.key"
mkdir -p "keys/issued"

echo "Выпуск ключа: $EMAIL срок=[$TERM] устройство=[$DEVICE]"
# shellcheck disable=SC2086
if ! python -m licensing.issuer --email "$EMAIL" $EXPIRE_ARGS --device "$DEVICE" > "$OUTFILE.tmp"; then
    echo "Выпуск не удался; текст ошибки выше."
    rm -f "$OUTFILE.tmp"
    exit 1
fi
mv "$OUTFILE.tmp" "$OUTFILE"

KEY="$(tr -d '\r\n' < "$OUTFILE")"

echo
echo "──────────────────────────────────────────────"
echo "Лицензионный ключ (сохранён в $OUTFILE):"
echo
echo "$KEY"
echo
echo "Отправьте клиенту файл ключа (например, письмом):"
echo "  termux-share -a android.intent.action.SEND \"$OUTFILE\""
echo "Клиент в программе: Помощь - Лицензия - «Загрузить файл ключа…»"
echo
echo "Журнал выдачи: keys/issued/registry.jsonl"
echo "──────────────────────────────────────────────"
