#!/bin/bash
# Reproduce las pruebas del apartado 4.5 del TFT en un equipo Linux o macOS.
# Requisitos: Python 3.12+, OpenSSL y, para la fase 3, OWASP ZAP (variable ZAP_HOME).
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; EV="$ROOT/evidencias"; RUN="$ROOT/.run"
mkdir -p "$RUN" "$EV"
[ -d "$ROOT/.venv" ] || python3 -m venv "$ROOT/.venv"
. "$ROOT/.venv/bin/activate"
pip install -q -r "$ROOT/cms_seguro/requirements.txt" -r "$ROOT/cms_seguro/requirements-dev.txt" requests cvss
export DEMO_PASSWORD="${DEMO_PASSWORD:-Demo-Pass-2026!}"
[ -f "$RUN/cert.pem" ] || openssl req -x509 -newkey rsa:2048 -nodes -keyout "$RUN/key.pem" -out "$RUN/cert.pem" -days 30 -subj "/CN=localhost" 2>/dev/null
[ -f "$RUN/secret" ] || python -c "import secrets;print(secrets.token_urlsafe(50))" > "$RUN/secret"
pkill -f "gunicorn config.wsgi"; pkill -f "manage.py runserver"; sleep 1

cd "$ROOT/cms_seguro" && rm -rf db.sqlite3 private_uploads logs staticfiles
export DJANGO_SECRET_KEY="$(cat "$RUN/secret")" DJANGO_CSRF_TRUSTED_ORIGINS=https://localhost:8443
python manage.py migrate -v0 && python manage.py seed_demo && python manage.py collectstatic --noinput -v0
(nohup gunicorn config.wsgi:application -b 127.0.0.1:8443 --certfile "$RUN/cert.pem" --keyfile "$RUN/key.pem" -w 2 > "$RUN/gunicorn.log" 2>&1 &)
python manage.py test -v0 && coverage run manage.py test -v0 && coverage report > "$EV/coverage_cms_seguro.txt"

cd "$ROOT/cms_base" && rm -rf db.sqlite3 media
python manage.py migrate -v0 && python manage.py seed_demo
(nohup python manage.py runserver 127.0.0.1:8000 --noreload > "$RUN/base.log" 2>&1 &)
sleep 4

cd "$ROOT"
python pruebas/abuse_tests.py linea_base http://127.0.0.1:8000 "$EV/abuso_linea_base.json"
python pruebas/abuse_tests.py version_segura https://localhost:8443 "$EV/abuso_version_segura.json"
for p in cms_base cms_seguro; do
  bandit -r $p -x "$p/*/migrations,$p/*/tests.py" -f json -o "$EV/bandit_$p.json" -q
  pip-audit -r $p/requirements.txt -f json -o "$EV/pip_audit_$p.json" --progress-spinner off
done
(cd cms_seguro && python manage.py check --deploy > "$EV/check_deploy_cms_seguro.txt" 2>&1)
(cd cms_base && python manage.py check --deploy > "$EV/check_deploy_cms_base.txt" 2>&1)
python pruebas/asvs_eval.py pruebas/asvs_4.0.3.csv "$EV/asvs_l1.json"

if [ -n "${ZAP_HOME:-}" ]; then
  "$ZAP_HOME/zap.sh" -cmd -quickurl "http://127.0.0.1:8000/?q=prueba" -quickout "$EV/zap_base.json"
  "$ZAP_HOME/zap.sh" -cmd -quickurl "https://localhost:8443/?q=prueba&categoria=noticias" -quickout "$EV/zap_seguro.json"
fi
echo "Pruebas terminadas. Evidencias en $EV"
