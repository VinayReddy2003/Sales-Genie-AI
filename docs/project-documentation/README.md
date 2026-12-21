# Project Documentation

This folder contains the primary user-facing and operational documentation for SalesGenie AI.

## Documents

| Document | Purpose |
|---|---|
| [API Reference](API_REFERENCE.md) | Consolidated API endpoints, request/response contracts, examples and limitations |
| [User Guide](USER_GUIDE.md) | Instructions for using the application's features |
| [Deployment Guide](DEPLOYMENT_GUIDE.md) | Local setup, environment configuration, migrations and startup |
| [Known Issues](KNOWN_ISSUES.md) | Documented limitations and evidence gaps |

## Project overview

See the [root README](../../README.md) for the project overview, features, technology stack, architecture and installation summary.

## Related technical documentation

These supporting documents remain in their existing locations:

- [CRM API Demonstration Guide](../crm-api-documentation.md)
- [Machine Learning Methodology](../ML_METHODOLOGY.md)
- [Test Results](../TEST_RESULTS.md)
- [Backend Audits](../backend-audits/)

The root README and supporting technical references are not duplicated or moved into this folder.

## API accuracy

API_REFERENCE.md consolidates the former API_DOCUMENTATION.md and API_CONTRACTS.md. Conflicts between the source documents are explicitly recorded. The running application's Swagger UI at `/docs` and OpenAPI schema at `/openapi.json` remain authoritative for the current runtime.
