# FinRisk

**Simulador de inversiones y análisis probabilístico de riesgo financiero.**

Aplicación web diseñada para analizar carteras de inversión mediante algoritmos probabilísticos y técnicas de diseño y análisis de algoritmos:

- Selección de activos financieros y descarga de precios históricos mediante Yahoo Finance (`yfinance`) con caché local en MySQL.
- Simulación de miles de escenarios de mercado utilizando **Monte Carlo**.
- Cálculo de riesgo de cartera: **VaR**, **CVaR**, **volatilidad** y **ratio de Sharpe**.
- Búsqueda de distribuciones óptimas de inversión con **Backtracking** y algoritmos **Las Vegas**.
- Simulación de crisis financieras y escenarios hipotéticos (*Stress Testing*).
- Comparativa de tiempos de ejecución y evaluación de **paralelismo**.

## Arquitectura

- **Frontend:** React + TypeScript + Vite + Tailwind CSS (`frontend/`)
- **Backend:** Python + FastAPI + SQLAlchemy 2.0 + Alembic (`backend/`)
- **Motor Algorítmico:** NumPy + SciPy + Multiprocessing (`backend/app/engine/`)
- **Base de Datos:** MySQL 8.0 en Docker Compose (`docker-compose.yml`)
- **API Externa:** Yahoo Finance (`yfinance`) con persistencia local en MySQL

## Requisitos Previos

- Docker Desktop (con Docker Compose)
- Python 3.11+
- Node.js 20+ y npm

## Inicio Rápido

1. **Variables de entorno**
   ```powershell
   Copy-Item .env.example .env
   ```

2. **Levantar MySQL 8.0**
   ```powershell
   docker compose up -d
   ```

3. **Backend (FastAPI)**
   ```powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   alembic upgrade head
   uvicorn app.main:app --reload --port 8000
   ```
   Documentación interactiva: `http://localhost:8000/docs`

4. **Frontend (React + Vite)**
   ```powershell
   cd frontend
   npm install
   npm run dev
   ```
   Aplicación web: `http://localhost:5173`

## Estructura del Proyecto

```text
FinRisk/
├── docker-compose.yml
├── .env.example
├── backend/
│   ├── alembic/             # Migraciones de esquema MySQL
│   ├── app/
│   │   ├── api/v1/          # Endpoints REST versionados
│   │   ├── core/            # Configuración (pydantic-settings)
│   │   ├── db/              # Conexión SQLAlchemy
│   │   ├── engine/          # Motor algorítmico (Monte Carlo, Backtracking, Las Vegas, Paralelismo)
│   │   ├── models/          # Modelos ORM (Asset, HistoricalPrice, SimulationRun, SimulationResult)
│   │   ├── schemas/         # Esquemas Pydantic
│   │   └── services/        # Lógica de negocio y adaptador yfinance
│   └── tests/               # Pruebas automatizadas (pytest)
└── frontend/
    └── src/                 # Dashboard y vistas en React + TypeScript + Tailwind
```
