# Frontend

Web client for the advanced RAG system. UI components, feature modules, API clients, and hooks belong here.

## Development

```bash
npm install
npm run dev
```

Build and test locally with:

```bash
npm run build
npm test
```

Set `VITE_API_BASE_URL` when the API is not running at `http://127.0.0.1:8000`.
The app provides login and registration, stores only the access token locally,
and protects the authenticated workspace shell with client-side routing.

