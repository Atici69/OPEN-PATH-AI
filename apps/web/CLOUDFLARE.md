# Cloudflare Workers deployment

This Next.js application is deployed to Cloudflare Workers using the OpenNext adapter.

## Cloudflare Workers Builds settings

- Repository: `Atici69/OPEN-PATH-AI`
- Production branch: `main`
- Root directory: `apps/web`
- Build command: `npm run cf:build`
- Deploy command: `npx opennextjs-cloudflare deploy`
- Preview command: `npx opennextjs-cloudflare preview`
- Build output directory: leave empty (the Wrangler config points to `.open-next/assets`).

Use Node.js 22 or newer for the build environment.

## Runtime configuration

The Worker entry point and static assets are configured in `wrangler.jsonc`.
The `nodejs_compat` flag is required by the OpenNext runtime.

Set application secrets and environment variables in Cloudflare Workers > Settings > Variables and Secrets. Do not commit production credentials to this repository.

The API, PostgreSQL/PostGIS, and Redis services are separate from this Next.js Worker. Deploying this Worker publishes the web frontend only; configure a reachable API base URL in the Cloudflare environment before enabling production flows that call the API.

## Local commands

```bash
npm install
npm run cf:build
npm run preview
npm run deploy
```
