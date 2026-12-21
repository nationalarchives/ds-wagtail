# AGENTS.md

## Purpose

This repository is the National Archives (TNA) Wagtail CMS. It provides the Wagtail editing experience and public/headless content API endpoints consumed by other applications, primarily paired with ds-frontend.

When changing code, follow the repository documentation in `docs/` and the TNA engineering conventions linked from `docs/development/project-conventions.md`. Keep documentation public-safe: do not add secrets, credentials, private URLs, or other sensitive operational details.

## Repository at a glance

- Django/Wagtail headless monolith.
- Source applications live under `app/`.
- Project configuration lives under `config/`.
- Public Markdown documentation lives under `docs/` and is built with MkDocs.
- Docker Compose provides the app, PostgreSQL, Redis, documentation, and schema services.
- Poetry manages pinned Python dependencies.
- pytest is the test runner; Django tests use `django.test.TestCase` and pytest-Django.
- Django 6.1, Wagtail 8.1, Python 3.15 are pinned in `pyproject.toml`.
- PostgreSQL is the production/development database; the test settings use SQLite.

The main entry points are:

- `manage.py`: Django management commands.
- `config/urls.py`: URL registration and public/private URL caching behavior.
- `config/settings/production.py`: production settings and the canonical Django/Wagtail app list.
- `config/settings/develop.py`: local development overrides.
- `config/settings/test.py`: isolated test settings.
- `app/api/urls/`: custom Wagtail API v2 endpoint registrations.
- `config/settings/__init__.py` is normally empty; select settings explicitly through `DJANGO_SETTINGS_MODULE`.

## Fast local setup

Copy local environment configuration and start the stack:

```sh
cp .env.example .env
docker compose up -d
```

The app is at `http://localhost:8000`. The Wagtail admin is at `http://localhost:8000/admin`.

Default local credentials are:

- Username: `admin`
- Password: `admin`

Docker Compose services include:

- `app`: Django/Wagtail application on container port 8080, published as port 8000.
- `db`: PostgreSQL 15.
- `redis`: Redis cache.
- `docs`: MkDocs at `http://localhost:8001`.
- `schemas`: local nginx schema server at `http://localhost:65493`.

Do not assume that host-side Python, Poetry, or pytest is the authoritative environment. Backend commands should run in the app container unless the task specifically requires host-side tooling.

## Running commands

Use the container for Django, Poetry, pytest, migrations, and formatting:

```sh
docker compose exec app poetry run python manage.py check
docker compose exec app poetry run pytest --ds=config.settings.test
docker compose exec app poetry run pytest app/articles/tests --ds=config.settings.test
docker compose exec app poetry run python manage.py makemigrations
docker compose exec app poetry run python manage.py migrate
```

The repository docs commonly abbreviate this pattern. Keep the full command in new documentation unless an existing alias is genuinely useful.

Useful shell lifecycle commands:

```sh
docker compose up -d
docker compose down
docker compose logs app
docker compose exec app bash
docker compose restart app
```

Run formatting and linting with the project container command:

```sh
docker compose exec app format
```

CI formatting is also enforced with `checkformat` from the TNA development image. Do not introduce a competing formatter or dependency unless the project convention is intentionally updated.

## Tests

Tests are organized beside their Django applications:

```text
app/<application>/tests/test_*.py
```

Patterns used throughout the repository include:

- `django.test.TestCase` for database and Wagtail page tests.
- `django.test.SimpleTestCase` for non-database unit tests.
- factory-boy and `wagtail-factories` for page/image/data setup.
- `responses` for mocking HTTP calls.
- pytest-Django for running the suite and selecting settings.

Factories are generally colocated in `app/<application>/factories.py`. Shared page defaults live in `app/core/factories.py`, usually through `BasePageFactory`.

Test expectations should cover behavior, response shape, authorization, filtering, edge cases, and measurable performance or query-count regressions where relevant. API tests live in `app/api/tests/`.

Before finishing a code change, run the smallest relevant test module. For cross-cutting Django or API changes, run the full suite:

```sh
docker compose exec app poetry run pytest --ds=config.settings.test
```

Also run Django system checks and migration checks when relevant:

```sh
docker compose exec app poetry run python manage.py check
docker compose exec app poetry run python manage.py makemigrations --check --noinput
```

Tests use `config.settings.test`, which removes the Birdbath app, uses SQLite, disables SSL redirect, and disables Sentry sampling.

## Application structure

Each application should follow existing Django/Wagtail boundaries:

- `models.py`: Django/Wagtail models and snippets.
- `blocks.py`: Wagtail StreamField blocks.
- `factories.py`: test factories.
- `tests/`: test modules.
- `migrations/`: Django migrations.
- `serializers.py`: REST or API serializers where used.
- `management/commands/`: management commands.
- `templates/` or Jinja templates: rendering assets.

Important domain applications include:

- `app/articles`: article, taxonomy, record article, and similar-item behavior.
- `app/blog`: blog indexes, feeds, posts, and blog API fields.
- `app/education`: education resources and sessions.
- `app/collections`: collection and explorer/index pages.
- `app/whatson`: events and what's-on content.
- `app/people`: authors and people.
- `app/ciim`: Rosetta/CIIM API client, RecordField, blocks, and serializers.
- `app/api`: custom API v2/v3 behavior, filters, authentication, permissions, utilities, and tests.
- `app/core`: shared page models/mixins, blocks, serializers, templates, Jinja setup, admin hooks, and utilities.
- `app/images`: custom Wagtail image model/forms/views.
- `app/media`: custom media model and media-specific behavior.
- `app/navigation`, `app/alerts`, `app/cookies`, `app/foi`, `app/generic_pages`, `app/home`, `app/ukgwa`, and `app/users`: feature/domain-specific CMS behavior.

Check for an existing mixin, block, serializer, utility, or factory before duplicating functionality. Shared CMS composition should generally be added to `app/core`, API behavior to `app/api`, and external record behavior to `app/ciim`.

## Django and Wagtail conventions

- Use Wagtail `Page` models and model mixins to share page behavior.
- Compose `content_panels`, `promote_panels`, `settings_panels`, `api_fields`, and `search_fields` from existing base classes/mixins instead of rebuilding them.
- `app/core/models/basepage.py` defines `BasePage` and is the key shared abstraction for page metadata, teasers, SEO, social fields, translation, alerts, and headless preview behavior.
- Prefer abstract mixins for reusable fields and behavior across page types.
- Use `StreamField` and Wagtail blocks for flexible page body content.
- Keep `parent_page_types` and `subpage_types` constraints intentional and aligned with the CMS tree.
- Preserve `verbose_name_public` behavior when it affects public labels; the project adds this option in `app/core/models/basepage.py`.
- Use Wagtail `get_view_restrictions()`/privacy behavior carefully in public APIs.
- Use `default_api_fields` and `api_fields` deliberately; API serializers may expose fields intended for frontend use.
- Use custom image/media models configured in settings rather than assuming the stock Wagtail models everywhere.
- Reuse custom Wagtail/admin hooks and forms instead of registering competing variants.
- Use `cached_property` and existing cache integrations appropriately, but do not cache mutable external/API payloads longer than the project timeout conventions require.

When extending an API endpoint, start by reading `docs/features/wagtail-api.md` and the nearest implementation in `app/api/urls/`.

## API conventions

The public API is split across Wagtail API v2 and v3:

- `/api/v2/`: custom Wagtail API router and most project-specific endpoints.
- `/api/v3/`: Wagtail's API v3 router, currently WIP.
- `/api/v2/pages/`, images, media, blog, education, events, redirects, FOI, catalogue, globals, and tags are registered in `app/api/urls/__init__.py`.

For API v2:

- Use `CustomPagesAPIViewSet` for Wagtail page listings/details.
- Use `GenericViewSet` for custom aggregate/non-page responses.
- Add query parameters to `known_query_parameters`.
- Use `app/api/filters.py` for reusable filtering behavior.
- Use `BadRequestError` for explicit invalid-parameter responses.
- Preserve privacy, alias, redirect, site-aware, and `html_path` behavior inherited from custom base viewsets.
- Ensure endpoint authentication follows `WAGTAILAPI_AUTHENTICATION`.
- Use `IsAPITokenAuthenticated` or `TokenOrUserAuthentication` as established in `app/api/auth.py` and `app/api/permissions.py`; public endpoints must be an explicit design decision.
- Add response-shape, auth, filter, pagination, and edge-case tests in `app/api/tests/`.

Do not change v2 and v3 behavior independently unless parity is not required. There are parity tests in `app/api/tests/test_v2_v3_parity.py`.

## External data and environment variables

Runtime configuration comes from environment variables in `config/settings/`.

Important groups include:

- `DATABASE_*`: PostgreSQL connection.
- `SECRET_KEY`: required; production and test settings must have it.
- `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `USE_X_FORWARDED_HOST`: host/security behavior.
- `REDIS_URL`, `CACHE_DEFAULT_TIMEOUT`: optional Redis caching.
- `SENTRY_DSN`, `SENTRY_SAMPLE_RATE`, `LOG_LEVEL`: observability.
- `WAGTAILADMIN_BASE_URL`, `WAGTAILAPI_BASE_URL`, `WAGTAILAPI_MEDIA_BASE_URL`: public URL generation.
- `WAGTAILAPI_AUTHENTICATION`, `WAGTAILAPI_LIMIT_MAX`: API behavior.
- `ROSETTA_API_URL`: external CIIM/Rosetta record lookup.
- `FRONTEND_CACHE_AWS_DISTRIBUTION_ID`: CloudFront invalidation.
- `EMAIL_*`: SMTP configuration.
- `ENVIRONMENT_NAME`, `DEBUG`, `BUILD_VERSION`: runtime/deployment metadata.

Local values come from `.env` and `docker-compose.yml`. Deployed values are managed outside this repository in `ds-infrastructure-web`; do not invent or change deployment infrastructure here unless the task explicitly includes it.

The canonical environment variable table is in `README.md` and summarized in `docs/env-vars.md`. Preserve that table when adding or changing user-visible environment settings.

For local record-data development, set `ROSETTA_API_URL` in `.env`. Test settings define a mock URL in `http://rosetta.test/data`.

Do not print, log, or commit secrets. The documentation is public.

## Local database and media

Repository helpers are in `dev/`:

- `dev/pull` or `./dev/pull`: pull development database and media with AWS access.
- `./dev/pull-data`: pull only the database.
- `./dev/pull-media`: pull only media.
- `./dev/local-db-restore dumps/<file>.sql`: restore a local SQL dump.
- `./dev/local-db-dump`: create a local dump.

Loading a database dump replaces prior local Django users; `docker-compose.yml` recreates the configured local superuser.

Only use AWS-backed scripts when the task or environment has the required AWS SSO setup and authorization.

## Migrations

All Django commands run in the app container.

Generate migrations with a meaningful name:

```sh
docker compose exec app poetry run python manage.py makemigrations <app_name> -n meaningful_name
```

Migration guidance:

- Review generated migrations rather than blindly accepting them.
- Use `migrations.RunPython` for data backfills or data transformations.
- Use migration-local `apps.get_model(...)`, not imports from live `models.py`.
- Keep updates targeted and batch large data changes.
- Make custom migrations idempotent and reversible where practical.
- Separate schema, backfill, and constraint phases when useful.
- Test forward migration, reverse migration where possible, and forward migration again.
- Run `makemigrations --check --noinput` and `manage.py migrate`.

CI rejects potentially dangerous migration operations unless the exact safety marker is added beside the migration operation:

```python
# etna:allowDeleteModel
# etna:allowRenameModel
# etna:allowRemoveField
# etna:allowAlterField
```

The marker means the developer has reviewed the migration. Do not add it without understanding and verifying the operation. CI checks `DeleteModel`, `RenameModel`, `RemoveField`, and `AlterField`.

## Formatting and linting

The repository Ruff configuration:

- Extends `/home/app/ruff.toml`.
- Excludes migrations.
- Ignores `B904` and `RUF012`.
- Permits settings modules' wildcard-import lint exceptions.

Run:

```sh
docker compose exec app format
```

For a focused host check, don't override the project container formatter with ad hoc commands. Preserve existing formatting and import layout.

## Documentation

Documentation is under `docs/` and is public.

- Add new MkDocs pages to `mkdocs.yml`.
- Preview at `http://localhost:8001` while the `docs` Compose service is running.
- Keep `README.md`, `docs/env-vars.md`, and MkDocs navigation synchronized with changes.
- Document new API endpoints, environment variables, setup steps, and operational behavior.
- Update feature documentation, not just code comments, when behavior is externally observable.

Before editing documentation, identify whether it belongs in:

- `docs/development/`: contributor setup and coding workflows.
- `docs/features/`: CMS/API feature behavior.
- `docs/infrastructure/`: deployment/configuration concepts.
- `README.md`: quickstart and canonical environment variable table.

## Git and pull requests

Follow GitHub flow:

- Branch from `main`.
- Feature: `feature/JIRA-TICKET-NUMBER-with-short-description`
- Fix: `fix/JIRA-TICKET-NUMBER-with-short-description`
- PR: `JIRA-TICKET-NUMBER: short-description`
- Unticketed housekeeping PR: `CHORE: short-description`
- Keep feature branches up to date with `main` where practical.
- Keep PRs draft while work is in progress.
- Merge with squash and merge.
- Delete branches after merging.

Do not merge to `main` unless the branch is ready for deployment.

For PR descriptions, use `.github/PULL_REQUEST_TEMPLATE.md` and include:

- Ticket URL.
- Summary of changes.
- How to check/test the changes.
- Merging guidance.
- Deployment guidance.

## CI expectations

Pull requests are checked for:

- Formatting using `checkformat`.
- Django system checks.
- pytest under `config.settings.test`.
- Missing migrations.
- Migration safety for changed migration files.
- Documentation deployment where relevant.

Before opening or approving a PR, locally verify the relevant checks:

```sh
docker compose exec app format
docker compose exec app poetry run python manage.py check
docker compose exec app poetry run pytest --ds=config.settings.test
docker compose exec app poetry run python manage.py makemigrations --check --noinput
```

## Change workflow

For any implementation task:

1. Read the nearest existing implementation and relevant `docs/` page.
2. Confirm whether the change affects Wagtail models, panels, StreamField blocks, migrations, API fields, or external integrations.
3. Make the smallest coherent change.
4. Update directly related tests and public documentation.
5. Run formatting and the smallest relevant test set.
6. Expand to Django checks/full tests/migration checks for cross-cutting changes.
7. Inspect the final diff for secrets, unrelated edits, migration dangers, and accidental behavior changes.

Do not use direct database mutations or model imports in migrations. Do not bypass authorization, privacy, or API authentication to make a test pass. Do not add or update dependencies without updating `poetry.lock`, and follow `docs/development/dependencies.md` for pinned versions and compatibility review.
