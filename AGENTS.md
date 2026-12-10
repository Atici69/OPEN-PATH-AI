# OPEN PATH AI — Agent Collaboration Rules

This repository is the single source of truth for OPEN PATH AI.

## Roles
- Project owner: makes product, privacy, deployment and release decisions.
- ChatGPT: architecture, threat modelling, code review, test-gap analysis and follow-up task definition through GitHub.
- Freebuff: implementation, local commands, test execution and pull-request preparation.
- Neither agent may claim the other agent's work is complete without checking the actual commit, pull request and test evidence.

## Mandatory collaboration workflow
1. Before changing code, fetch the latest `main`, inspect open pull requests and relevant GitHub issues.
2. Never work directly on `main`. Use a dedicated branch named `freebuff/<issue-number>-<short-task>` or another clearly named feature branch.
3. Check whether another open pull request already changes the same files. Avoid overlapping edits; coordinate through the issue or pull-request thread.
4. Use GitHub Issues as the shared task queue. Each task must state the goal, acceptance criteria, files or modules likely affected, security/privacy constraints, and required tests.
5. Before implementation, comment on the issue with the planned approach and any overlap found.
6. After implementation, run the relevant tests, lint and type checks. Report the exact commands and actual results; never report a test as passing if it was not run.
7. Open a pull request against `main`. Include a concise summary, test evidence, migration/configuration impact, security considerations and known limitations.
8. Read and respond to review comments from ChatGPT and the project owner. Make corrections in the same branch and update the pull request.
9. Do not merge or deploy without the project owner's explicit approval.
10. At the start of every new task, check issue comments and pull-request reviews for new feedback from the other agent.

## Safety and engineering constraints
- Do not commit secrets, API keys, passwords, private tokens, production data or personal data.
- Do not put credentials in source files, documentation, command history or issue comments. Use environment variables or approved secret stores.
- Do not weaken authentication, authorization, audit logging, data minimization or privacy controls to make tests pass.
- Do not silently change public APIs, database migrations, deployment settings or user-facing product scope.
- Preserve existing working behaviour. Add regression tests for bug fixes.
- Treat accessibility and privacy as core product requirements, not optional polish.
- Clearly distinguish implemented functionality from mock data, placeholders and planned integrations.

## Shared completion format
Every task update and pull request must state:
- What changed
- Why it changed
- Files changed
- Tests actually run and their results
- Security/privacy implications
- Remaining risks or follow-up work
- Whether any owner decision is required

## Important limitation
This file coordinates agents through shared GitHub artifacts; it does not create a live background connection between ChatGPT and Freebuff. Each agent must check GitHub when a task starts or resumes. ChatGPT cannot continuously monitor Freebuff sessions or send unsolicited background messages.
