# DB Maintenance Skill

## Description

Performs database maintenance tasks for the TimescaleDB instance, including table initialization, data cleanup, and hypertable optimization. Ensures the DB is properly set up and performant.

## Workflow

1. **Identify Task:** Determine the maintenance type (init tables, clean old data, optimize hypertables).

2. **Execute Operations:** Run `src.database.init_table()` for setup, or custom SQL for cleanup/optimization.

3. **Verify State:** Check table existence, data integrity, and hypertable status.

## Usage

Invoke for DB setup ("init DB"), cleanup ("remove data older than 1 year"), or optimization ("compress chunks").

## Arguments

- **task**: String like "init", "cleanup", "optimize".
- **parameters**: Additional params (e.g., retention period for cleanup).

## Completion Checks

- Tables exist and are hypertables.
- Data cleaned or optimized as requested.
- No errors in DB logs.