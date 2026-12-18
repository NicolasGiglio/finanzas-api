# 💸 Finanzas — API REST + SPA de control de gastos

API REST en **Python/Flask** para registrar ingresos y gastos personales, con un frontend **SPA en JavaScript puro** (sin frameworks ni librerías de gráficos).

[![CI](https://github.com/NicolasGiglio/finanzas-api/actions/workflows/ci.yml/badge.svg)](https://github.com/NicolasGiglio/finanzas-api/actions/workflows/ci.yml)

🔗 **Demo online:** https://finanzas-nicolasgiglio.onrender.com

**Stack:** Python 3.12 · Flask 3 · SQLite · pytest · JavaScript (ES modules) · HTML5 · CSS3 · SVG

![Captura](docs/captura.png)

## ✨ Funcionalidades

- CRUD completo de transacciones vía API REST (JSON).
- Resumen mensual: ingresos, gastos, balance, tasa de ahorro, gastos por categoría y evolución de 6 meses.
- Filtros por mes, tipo y texto; exportación a CSV.
- Frontend con navegación por mes, modal (`<dialog>`) para alta/edición, notificaciones *toast* y **gráfico de barras dibujado en SVG a mano**.
- **18 tests automatizados** con pytest (validaciones, CRUD, filtros, resumen, CSV).

## 🧠 Decisiones técnicas

- **Montos en centavos (enteros):** evita errores de punto flotante (`0.1 + 0.2 ≠ 0.3`). Hay un test que lo verifica.
- **Validación con `Decimal`** y mensajes de error por campo (`400` con `{"detalles": {...}}`).
- La categoría debe corresponder al tipo (no se puede cargar "Sueldo" como gasto).
- **Application Factory** + Blueprints: permite crear instancias aisladas para tests con una base temporal.
- Consultas 100% parametrizadas; el frontend escapa todo el contenido dinámico antes de insertarlo.

## 📡 Endpoints

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/api/categorias` | Lista de categorías |
| GET | `/api/transacciones?mes=YYYY-MM&tipo=&q=&categoria_id=` | Lista filtrada |
| GET | `/api/transacciones/<id>` | Detalle |
| POST | `/api/transacciones` | Crear |
| PUT | `/api/transacciones/<id>` | Actualizar |
| DELETE | `/api/transacciones/<id>` | Eliminar |
| GET | `/api/transacciones/exportar?mes=` | Descarga CSV |
| GET | `/api/resumen?mes=YYYY-MM` | Totales y estadísticas |

Ejemplo:

```bash
curl -X POST http://127.0.0.1:5000/api/transacciones \
     -H "Content-Type: application/json" \
     -d '{"descripcion":"Supermercado","monto":12500.50,"tipo":"gasto","categoria_id":5,"fecha":"2026-12-10"}'
```

## 🚀 Instalación

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/Mac: source .venv/bin/activate)
pip install -r requirements.txt
python run.py                    # crea la base con datos demo y abre http://127.0.0.1:5000
```

Otros comandos:

```bash
flask --app app init-db --demo   # reiniciar la base con datos de ejemplo
pytest -v                        # correr los tests
```

## 🗂️ Estructura

```
finanzas-api/
├── app/
│   ├── __init__.py     create_app() (Application Factory)
│   ├── api.py          Blueprint con los endpoints REST
│   ├── db.py           Conexión SQLite, comando init-db y datos demo
│   ├── validacion.py   Validación de entrada
│   ├── schema.sql      Esquema de la base
│   └── static/         Frontend SPA (index.html, app.js, styles.css)
├── tests/              Tests con pytest
├── requirements.txt
└── run.py
```

## ☁️ Desplegar en Render

El repositorio incluye `render.yaml`, así que se publica con un clic en el plan gratuito de Render:

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/NicolasGiglio/finanzas-api)

> En el plan gratuito el servicio se suspende tras 15 minutos sin visitas: el primer acceso puede tardar alrededor de un minuto. Los datos son de demostración y se reinician con cada arranque.
