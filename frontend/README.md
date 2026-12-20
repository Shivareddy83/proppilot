# PropPilot AI — Real Estate AI Automation Platform

Production-oriented React + TypeScript + Vite marketing/product experience based on the supplied master build specification.

## Stack
- React + TypeScript + Vite
- Tailwind CSS v4
- React Router
- Framer Motion
- TanStack Query dependency-ready
- React Hook Form + Zod
- API abstraction under `src/services/api`

## Run
```bash
npm install
npm run build
npm run test
npm run dev
```

## Routes
`/`, `/product`, `/solutions`, `/how-it-works`, `/integrations`, `/pricing`, `/book-a-call`, `/login`, `/signup`

## Honesty boundary
All lead scores, dashboard metrics, property matches, conversations and bookings in this V1 frontend are demo data. No real integrations, credentials, CRM, calendar, WhatsApp, voice provider, or backend authorization are claimed as implemented.

## Future backend contract
FastAPI/Python 3.12+, Pydantic v2, PostgreSQL, SQLAlchemy 2.x, Redis, n8n, Docker. Frontend API base is controlled by `VITE_API_BASE_URL`.
