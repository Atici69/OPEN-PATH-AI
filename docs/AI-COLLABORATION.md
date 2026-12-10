# ChatGPT ↔ Freebuff collaboration

## Purpose
Use GitHub as the shared coordination layer for OPEN PATH AI. ChatGPT and Freebuff do not share a live private conversation; they exchange work through issues, pull requests, commits and review comments.

## Freebuff setup
- Open this repository in Freebuff Desktop or CLI in a local project workspace.
- Review `.agents/mcp.json` before approving it. It starts the GitHub MCP server through `npx`.
- Configure a GitHub token as the local `GITHUB_TOKEN` environment variable. Do not paste the token into this repository, an issue, or a chat.
- Approve only the GitHub MCP tools needed for repository work. Prefer read-only permissions until write access is required.
- If the MCP server is unavailable, use Freebuff's built-in GitHub integration if enabled; do not use unofficial Freebuff API proxies.

## Important Freebuff distinction
Freebuff's documentation says Desktop/CLI MCP configuration is local. Browser Cloud sessions do not automatically see connectors configured on Desktop. For Cloud sessions, use the repository's native GitHub connection/integration if available, and explicitly ask the agent to inspect the collaboration issue and current pull requests.

## Normal handoff
1. The owner or ChatGPT creates a GitHub issue with acceptance criteria.
2. Freebuff reads the issue and its comments, plans the change, and implements on its own branch.
3. Freebuff opens a pull request and records actual test results.
4. ChatGPT reviews the pull request and leaves review comments or requests changes.
5. Freebuff addresses the comments and updates the pull request.
6. The owner approves merge and deployment.

## First instruction to Freebuff
"Read AGENTS.md and docs/AI-COLLABORATION.md. Check the OPEN PATH AI GitHub repository for the issue titled 'Set up shared ChatGPT–Freebuff collaboration'. Follow the issue and repository collaboration rules. Do not merge or deploy."
