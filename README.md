# FinRisk

**Simulador de inversiones y análisis probabilístico de riesgo financiero.**

Aplicación web cuantitativa para analizar y optimizar carteras de inversión:

- **Activos y Caché Local:** descarga de precios históricos desde Yahoo Finance (`yfinance`) con caché local persistente en archivos JSON para evitar consultas externas innecesarias.
- **Simulación Monte Carlo:** proyección de miles de escenarios correlacionados (Cholesky + GBM) y cálculo de **VaR**, **CVaR**, **volatilidad anualizada** y **ratio de Sharpe**.
- **Optimización de Carteras:** búsqueda exacta con poda (**Backtracking**) y búsqueda aleatoria verificada (**Las Vegas**) sobre la Frontera Eficiente.
- **Pruebas de Estrés:** simulación de crisis financieras históricas y escenarios hipotéticos con contagio de correlaciones.
- **Rendimiento y Paralelismo:** medición de *Speedup*, *Eficiencia* (Ley de Amdahl) y comparativa de tiempos entre algoritmos.

## Arquitectura

- **Frontend:** React + TypeScript + Vite + Tailwind CSS (`frontend/`)
- **Backend:** Python + FastAPI (`backend/`)
- **Motor Algorítmico:** NumPy + SciPy + `concurrent.futures` (`backend/app/engine/`)
- **Almacenamiento Local:** Caché JSON persistente en `backend/data/` (sin servidor SQL ni Docker)

## Inicio Rápido

1. **Backend (puerto 8000)**
   ```powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   uvicorn app.main:app --reload --port 8000
   ```
   Documentación interactiva: `http://localhost:8000/docs`

2. **Frontend (puerto 5173)**
   ```powershell
   cd frontend
   npm install
   npm run dev
   ```
   Aplicación web: `http://localhost:5173`
