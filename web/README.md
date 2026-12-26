{
  "name": "relay-web",
  "private": true,
  "version": "0.1.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "tsc --noEmit && vite build",
    "preview": "vite preview"
  },
  "dependencies": {
    "lucide-react": "0.468.0",
    "react": "18.3.1",
    "react-dom": "18.3.1"
  },
  "devDependencies": {
    "@types/react": "18.3.12",
    "@types/react-dom": "18.3.1",
    "@vitejs/plugin-react": "6.4.0",
    "typescript": "5.6.3",
    "vite": "8.4.6"
  }
}


## Browser end-to-end checks

Install dependencies with `npm install`, then install Chromium once with `npx playwright install chromium`. Run `npm run test:e2e` to exercise the public intake success receipt and its HTTP 429 error state in a real browser. These tests mock the API response: they validate browser interaction and UI handling, not a live backend deployment or full cross-service workflow.
