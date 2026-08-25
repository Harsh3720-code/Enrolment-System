# Frontend

React (Vite) student + admin UI for the college enrollment system. See the
top-level `README.md` for the full picture; this app talks to the FastAPI
backend at `VITE_API_URL` (defaults to `http://localhost:8000`).

```bash
npm install
npm run dev      # dev server on :5173
npm run build    # production build to dist/
```

## Structure

- `src/api.js` — axios client + all backend calls
- `src/AuthContext.jsx` — JWT auth state (stored in localStorage)
- `src/pages/` — Login/Register, Programs, MyApplications,
  ApplicationDetail (apply, upload docs, pay, chat), AdminDashboard,
  AdminApplicationDetail (review docs, override decisions)
- `src/components/` — NavBar, ChatWidget (talks to `/agent/chat`),
  StatusBadge, ProtectedRoute
