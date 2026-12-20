# Frontend testing

The source has been syntax-checked with TypeScript transpilation in the build environment.

When npm registry access is available:

```bash
npm install
npm run build
npm run test
npm run dev
```

The intended unit test is `src/App.test.tsx`. A browser smoke test should verify all nine routes and the booking form after dependencies are installed.
