# Modelo de desarrollo seguro para CMS: prueba de concepto

[![CI seguridad](https://github.com/carpediemservus/tft-cms-seguro/actions/workflows/ci.yml/badge.svg)](https://github.com/carpediemservus/tft-cms-seguro/actions/workflows/ci.yml)
![Python 3.13](https://img.shields.io/badge/python-3.13-blue)
![Django 5.2 LTS](https://img.shields.io/badge/django-5.2%20LTS-0c4b33)
[![Licencia MIT](https://img.shields.io/badge/licencia-MIT-lightgrey)](LICENSE)

Código de la prueba de concepto del Trabajo Fin de Título *Modelo de desarrollo seguro para CMS*
(Jesús Belmonte Miñano, Bàtxelor en Informática, UNIPRO).

El repositorio contiene dos versiones del mismo CMS, con las mismas funciones:

| Carpeta | Qué es |
|---|---|
| `cms_seguro/` | Versión que aplica el modelo de desarrollo seguro (capas de servicios y repositorio, controles de la tabla 5 del TFT). |
| `cms_base/` | Línea base construida con prácticas habituales pero inseguras. **Es vulnerable a propósito: no la despliegues nunca en un servidor accesible.** |
| `pruebas/` | Scripts de casos de abuso, evaluación del OWASP ASVS y ejecución completa del protocolo. |
| `evidencias/` | Informes generados el 04/12/2026 (Bandit, pip-audit, OWASP ZAP, casos de abuso, ASVS, cobertura). |

## Resultados

Pruebas ejecutadas el 04/12/2026 con las mismas herramientas y los mismos datos ficticios en las dos versiones.

| Métrica | Línea base | Versión segura |
|---|---|---|
| Ataques manuales explotados (casos de abuso) | 12 de 13 (92,3 %) | 0 de 13 (0 %) |
| Cumplimiento del OWASP ASVS 4.0.3 nivel 1 (88 requisitos aplicables) | 38,6 % | 93,2 % |
| Hallazgos con puntuación CVSS v3.1 | 3 altos, 7 medios, 1 bajo | Ninguno abierto |
| Avisos de `manage.py check --deploy` | 6 | 0 |
| Bandit (severidad media o alta) | 2 | 0 |
| Alertas de OWASP ZAP de riesgo medio o bajo | 4 | 0 |
| Pruebas automáticas | Sin pruebas | 55 superadas, cobertura del 93 % |

![Comparativa](capturas/comparativa.png)

| Inyección SQL en la línea base | Subida rechazada en la versión segura |
|---|---|
| ![Inyección SQL](capturas/base_inyeccion_sql.png) | ![Subida rechazada](capturas/seguro_subida_rechazada.png) |

El detalle de cada prueba está en [`evidencias/`](evidencias) y en el capítulo 4.5 de la memoria del TFT.

## Arquitectura de la versión segura

Las vistas no contienen consultas ni reglas de negocio: reciben la petición y llaman a un servicio.
Cada control vive en una sola capa.

| Capa | Archivo | Controles |
|---|---|---|
| Middleware | `config/settings.py`, `core/security.py` | CSRF, cookies `__Host-` seguras, HSTS, CSP, bloqueo de intentos (django-axes) |
| Formularios | `articles/forms.py` | Validación de entradas; tipo real de las imágenes con Pillow |
| Servicios | `articles/services.py` | Autorización con denegación por defecto, propiedad del recurso, filtrado de HTML, registro de eventos |
| Repositorio | `articles/repositories.py` | Acceso a datos solo mediante el ORM |
| Plantillas | `templates/` | Escape automático de salidas |

## Puesta en marcha de la versión segura

```bash
cd cms_seguro
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # rellena DJANGO_SECRET_KEY y DEMO_PASSWORD
set -a; . ./.env; set +a
python manage.py migrate
python manage.py seed_demo      # usuarios autor1, autor2, editor1 y admin1 con DEMO_PASSWORD
python manage.py collectstatic --noinput
# HTTPS local con certificado autofirmado
openssl req -x509 -newkey rsa:2048 -nodes -keyout key.pem -out cert.pem -days 30 -subj "/CN=localhost"
gunicorn config.wsgi:application -b 127.0.0.1:8443 --certfile cert.pem --keyfile key.pem
```

Abre `https://localhost:8443/`. La aplicación exige HTTPS: con `runserver` sobre HTTP no se puede iniciar sesión,
porque las cookies llevan el atributo `Secure` y el prefijo `__Host-`.

## Pruebas

```bash
cd cms_seguro
DJANGO_SECRET_KEY=solo-para-pruebas python manage.py test      # 55 pruebas
```

Para repetir todo el protocolo del apartado 4.3.1 (pruebas, Bandit, pip-audit, `check --deploy`, casos de abuso,
ASVS y, si `ZAP_HOME` apunta a una instalación de OWASP ZAP, el análisis dinámico):

```bash
ZAP_HOME=/ruta/a/ZAP_2.16.1 ./pruebas/run_all.sh
```

## Integración continua

`.github/workflows/ci.yml` ejecuta en cada *push* y *pull request* las pruebas con cobertura mínima del 80 %,
Bandit (severidad alta), pip-audit y `manage.py check --deploy`.

## Licencia

Código publicado bajo la [licencia MIT](LICENSE). La línea base se incluye solo con fines académicos y de comparación.
