# Env Setup Skill

## Description

Sets up the development environment for the trader project by copying configuration files, setting credentials, and running one-time setup scripts. Prepares the workspace for development and testing.

## Workflow

1. **Copy Config:** Copy `.env.example` to `.env`.

2. **Set Credentials:** Update `.env` with required values (DB_PASSWORD, etc.).

3. **Run Setup Scripts:** Execute `bash scripts/setup-git-filters.sh` for git filter configuration.

4. **Verify Setup:** Check that services can start and DB connects.

## Usage

Invoke on fresh clones or new environments, e.g., "set up the environment" or "initialize workspace".

## Arguments

- **credentials**: Dict of env vars to set (e.g., {"DB_PASSWORD": "secret"}).

## Completion Checks

- .env file exists with required vars.
- Git filters configured.
- Docker services start without errors.