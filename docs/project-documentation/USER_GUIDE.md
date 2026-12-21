# SalesGenie AI — User Guide

## 1. Introduction

SalesGenie AI is a sales management and decision-support platform that helps sales teams manage leads, understand prospects, generate outreach drafts, prioritize opportunities and monitor sales activity.

This guide explains how to use the application's main features.

## 2. Accessing the Application

Start the backend and frontend services.

| Component | Local URL |
|---|---|
| SalesGenie AI frontend | http://localhost:8501 |
| Backend API | http://127.0.0.1:8000 |
| API documentation | http://127.0.0.1:8000/docs |

Users must authenticate before accessing protected application functionality. Available operations depend on the assigned role and lead ownership.

## 3. Authentication and Access

1. Open the SalesGenie AI frontend.
2. Sign in using the configured authentication method.
3. The application validates the user's session.
4. Access is determined by the assigned role.

### User roles

| Role | Main permissions |
|---|---|
| Sales | Work with leads within the user's permitted ownership scope and use sales features. |
| Admin | Manage users and access requests and perform authorized administrative operations. |

Administrators can review access requests and approve, reject or revoke access.

## 4. Lead Management

The Lead Management module provides the main interface for maintaining prospect information.

### Creating a lead

1. Open the lead management page.
2. Select the option to create a lead.
3. Enter the company name and available contact information.
4. Add industry, lead status, source and other optional details.
5. Submit the form.
6. Verify that the lead appears in the lead list.

### Searching and filtering

Users can locate leads using available search and filter options, including:

- Company or contact search.
- Lead status.
- Industry.
- Active lead status.
- Pagination.

### Updating a lead

1. Locate the required lead.
2. Open its details.
3. Modify the permitted fields.
4. Save the changes.

### Importing leads using CSV

1. Prepare a CSV file using the supported lead fields.
2. Open the CSV import functionality.
3. Select the file.
4. Choose a duplicate-handling policy:
   - `reject` — reject duplicate records.
   - `skip` — skip duplicate records.
   - `update_existing` — update matching records using supplied non-empty values.
5. Submit the import.
6. Review the import summary and row-level errors.

### Exporting leads

Use the lead export functionality to download permitted lead records as a CSV file. Export access is restricted according to user role and ownership.

## 5. Lead Intelligence

Lead Intelligence generates structured observations using the information stored for a lead.

1. Select a lead.
2. Open its intelligence analysis.
3. Request an analysis.
4. Review the generated information.

The analysis can include:

- Company summary.
- Industry context.
- Potential needs.
- Potential opportunities.
- Observations.
- Information gaps.
- Qualification score and contributing factors.

The generated analysis is decision support, not independently verified research about the company.

## 6. AI Outreach Drafts

The outreach module generates draft messages for review.

1. Select the lead.
2. Choose the communication tone.
3. Select the communication goal.
4. Select the email length.
5. Generate the draft.
6. Review and edit the subject and message before using it.

Supported tones:

- Professional
- Friendly
- Concise
- Persuasive

Supported goals:

- Discovery call
- Introduction
- Follow-up
- Meeting request
- Re-engagement

**Important:** Generating an outreach draft does not send an email. The application stores the result as a draft.

If an external AI provider is unavailable or not configured, the application can use its local template fallback.

## 7. Lead Scoring

Lead Scoring helps users prioritize prospects.

1. Select a lead.
2. Request a score.
3. Review the calculated priority score.
4. Examine the contributing factors.
5. Review the recommended next action.

Results may include:

- Score from 0 to 100.
- Priority band.
- Contributing factors.
- Conversion estimate, when available.
- Prediction mode and model version.
- Recommended action and suggested outreach goal.

The score is a prioritization aid. Demonstration model estimates based on synthetic data must not be treated as validated real-world conversion forecasts.

## 8. CRM Integration

SalesGenie AI includes integration components for Salesforce and HubSpot.

Available CRM functionality includes field mappings, payload previews, synchronization workflows, synchronization logs and supported integration-management operations.

### Safe synchronization procedure

1. Configure the relevant CRM credentials and provider settings.
2. Open the CRM integration functionality.
3. Review the field mappings.
4. Preview the record.
5. Run the operation in dry-run mode first.
6. Verify the preview and synchronization result.
7. Enable live synchronization only after authorization and explicit confirmation.

Live synchronization requires the appropriate provider configuration and permissions.

**Environment limitation:** HubSpot endpoints may return HTTP 503 in the current local authentication configuration. Registered API routes do not necessarily mean the external integration is operational.

## 9. Conversation Intelligence

The conversation intelligence functionality accepts meeting transcripts and produces structured summaries.

A summary may contain:

- Meeting summary.
- Key discussion points.
- Customer concerns.
- Action items.
- Next steps.

Review the generated summary before saving or using it as a customer record. Avoid submitting confidential information unless the configured processing environment is approved for that data.

## 10. CRM Activities

Users can work with supported CRM activity types:

- Calls
- Meetings
- Tasks
- Notes

Activities can be associated with leads. Provider synchronization is subject to configuration, authorization and explicit live confirmation.

## 11. Analytics

The analytics functionality provides visibility into sales activity and lead performance.

Depending on the available data and permissions, users can review:

- Lead and pipeline summaries.
- Lead-level analytics.
- Response-time information.
- Sales activity and performance indicators.

Analytics are based on the records available in the configured database.

## 12. Security and Responsible Use

- Never share passwords, session cookies or access tokens.
- Do not commit API keys, OAuth secrets or database credentials.
- Use administrator access only for authorized administrative tasks.
- Verify lead information before acting on generated recommendations.
- Review AI-generated content before using it externally.
- Use CRM dry-run mode before live synchronization.
- Do not upload real customer data into unapproved environments.

## 13. Troubleshooting

| Issue | Recommended action |
|---|---|
| Frontend cannot connect to backend | Confirm that FastAPI is running on the configured backend URL. |
| Authentication fails | Verify credentials, session validity and JWT configuration. |
| Access denied | Check the user's role, lead ownership and access approval. |
| CSV import fails | Verify file format, required columns and duplicate policy. |
| AI provider unavailable | Check provider configuration; the local fallback may be used. |
| CRM synchronization unavailable | Verify provider credentials, permissions and integration availability. |
| API returns HTTP 422 | Review the request fields and validation messages. |
| API returns HTTP 503 | Check whether the required integration or service is enabled. |

For detailed API requests and responses, refer to:

- [`API Reference`](API_REFERENCE.md) — consolidated endpoint and request/response documentation.

---

**Document version:** 1.0
