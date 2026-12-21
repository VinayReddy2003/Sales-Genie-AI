# Team A – Individual Viva Score Sheet

## 1. Viva Scoring Rubric

The individual viva assessment evaluated each team member's technical knowledge, understanding of assigned responsibilities, problem-solving ability and awareness of the overall SalesGenie AI application.

Each assessment dimension was evaluated on a scale of 0 to 5, with the following weight distribution.

| Dimension | Weight | Evaluation Criteria |
|---|---:|---|
| Role-Specific Technical Knowledge | 40% | Understanding of assigned modules, implementation details, technologies, database structures and technical decisions. |
| Debugging and Problem-Solving | 25% | Ability to explain technical challenges, debugging approaches, error handling, testing and solutions. |
| Cross-Module Architecture Understanding | 20% | Understanding of how the frontend, FastAPI backend, database, AI capabilities and CRM integrations work together. |
| Communication and Explanation | 15% | Ability to explain technical concepts clearly, accurately and confidently. |
| **Total** | **100%** | |

### Scoring Guidelines

| Score | Evaluation Level |
|---:|---|
| 5 | Excellent understanding with accurate and complete explanations. |
| 4 | Good understanding with minor gaps in explanation. |
| 3 | Satisfactory understanding with some missing technical details. |
| 2 | Limited understanding with noticeable gaps. |
| 1 | Very limited understanding of the topic. |
| 0 | Unable to provide a relevant answer. |

**Final Score Calculation:**

Final Viva Score = (Technical Knowledge × 0.40) + (Debugging × 0.25) + (Cross-Module Understanding × 0.20) + (Communication × 0.15)

The weighted score is calculated out of 5 and converted to a score out of 20 by multiplying it by 4.

## 2. Individual Viva Score Summary

The following table presents the individual viva assessment results for Team A members.

| Team Member | Role | Technical Knowledge (/5) | Debugging (/5) | Cross-Module (/5) | Communication (/5) | Final Viva Score (/20) | Result |
|---|---|---:|---:|---:|---:|---:|---|
| **VASIREDDI RANI** | Project Lead / AI/ML Engineer | 5 | 3 | 5 | 5 | **18/20** | **PASS** |
| **BANKA VARUN** | Backend Developer | 5 | 4 | 5 | 5 | **19/20** | **PASS** |
| **JAYANT** | Database / DevOps Engineer | 4 | 5 | 4 | 4 | **17/20** | **PASS** |
| **P. VAISHNAVI** | Frontend Developer | 4 | 5 | 4 | 4 | **17/20** | **PASS** |
| **VINAY REDDY** | QA / Test Engineer | 5 | 4 | 5 | 5 | **19/20** | **PASS** |

## 3. Detailed Individual Viva Questions and Responses

### 3.1 VASIREDDI RANI – Project Lead / AI/ML Engineer

**Q1. What are the main objectives of the SalesGenie AI application?**

- **Key Points Covered:**
  - Explained how the application supports sales teams in managing and understanding their leads.
  - Discussed lead intelligence, lead scoring and AI-assisted outreach capabilities.
  - Explained how sales analytics and CRM-related workflows support sales operations.
  - Described the overall objective of improving lead management and sales decision-making.

**Q2. How does the lead-scoring functionality help sales teams?**

- **Key Points Covered:**
  - Explained how lead scoring helps prioritize leads based on relevant information and engagement indicators.
  - Discussed how the scoring system provides a structured assessment of lead quality.
  - Explained how scoring results and recommendations support follow-up decisions.
  - Highlighted the importance of making lead prioritization more organized.

**Q3. What is the purpose of AI-powered lead intelligence?**

- **Key Points Covered:**
  - Explained how available company and lead information is analyzed to generate useful insights.
  - Discussed how AI-assisted analysis reduces manual research effort.
  - Described how generated insights support sales representatives in understanding potential leads.
  - Explained how lead intelligence complements the lead-management workflow.

**Q4. How does AI outreach support the sales process?**

- **Key Points Covered:**
  - Explained how personalized outreach drafts are generated using available lead context.
  - Discussed how generated content helps sales representatives prepare communication.
  - Highlighted that users can review and edit drafts before using them.
  - Clarified that the application generates drafts rather than automatically sending messages.

**Q5. What are the major responsibilities of a project lead during development?**

- **Key Points Covered:**
  - Discussed coordination of development activities and project progress.
  - Explained how responsibilities and project tasks are organized among team members.
  - Described the importance of monitoring milestones and integration activities.
  - Highlighted communication and coordination across different project modules.

### 3.2 BANKA VARUN – Backend Developer

**Q1. Why was FastAPI selected for the SalesGenie AI backend?**

- **Key Points Covered:**
  - Explained how FastAPI supports the development of structured REST API endpoints.
  - Discussed Pydantic-based request validation and structured API responses.
  - Described automatic OpenAPI documentation and Swagger UI.
  - Explained how dependency injection supports reusable backend components and authentication checks.

**Q2. How does the backend handle lead creation and validation?**

- **Key Points Covered:**
  - Explained how API endpoints receive lead information through structured requests.
  - Discussed Pydantic schemas for validating incoming data.
  - Described how backend services handle business logic and database operations.
  - Explained how API responses communicate successful operations and validation errors.

**Q3. How is authentication and role-based access implemented?**

- **Key Points Covered:**
  - Explained the browser-session authentication workflow and session cookie handling.
  - Discussed Google authentication and account approval functionality.
  - Described role-based dependencies for controlling access to protected operations.
  - Explained how lead ownership restrictions help prevent unauthorized access to another user's records.

**Q4. How are CRM integration failures handled by the backend?**

- **Key Points Covered:**
  - Explained how provider communication is handled through CRM integration services.
  - Discussed timeout and provider-error handling.
  - Described configured retry mechanisms for handling eligible failures.
  - Explained controlled synchronization and dry-run behavior where supported.

**Q5. What performance improvements were made to the backend?**

- **Key Points Covered:**
  - Explained how database query performance was evaluated using performance testing.
  - Discussed the introduction of appropriate database indexes.
  - Compared request performance before and after indexing.
  - Described load and soak testing used to evaluate request handling and response times.

### 3.3 JAYANT – Database / DevOps Engineer

**Q1. What is the purpose of SQLAlchemy in the application?**

- **Key Points Covered:**
  - Explained how SQLAlchemy provides object-relational mapping for application entities.
  - Discussed how database models represent structured application data.
  - Described how SQLAlchemy supports database queries and persistence operations.

**Q2. Why are Alembic migrations used in the project?**

- **Key Points Covered:**
  - Explained how Alembic manages database schema changes.
  - Discussed version-controlled migration history.
  - Described how upgrade and downgrade operations support controlled schema changes.

**Q3. What is the purpose of Docker Compose in the project?**

- **Key Points Covered:**
  - Explained how Docker Compose manages multiple application services.
  - Discussed coordination between the backend, frontend and database containers.
  - Described how it provides a repeatable application environment.

**Q4. Why are database backups and recovery procedures important?**

- **Key Points Covered:**
  - Explained how backups protect application data against accidental loss.
  - Discussed restoring data after failures.
  - Described the importance of validating restored data and database recovery procedures.

**Q5. How does PostgreSQL support the application's data management?**

- **Key Points Covered:**
  - Explained how PostgreSQL provides relational data storage.
  - Discussed structured records, relationships and transaction management.
  - Described its role in supporting the application's database deployment environment.

### 3.4 P. VAISHNAVI – Frontend Developer

**Q1. Why was Streamlit used for the SalesGenie AI frontend?**

- **Key Points Covered:**
  - Explained how Streamlit supports the development of interactive Python applications.
  - Discussed its UI components for forms, tables, charts and navigation.
  - Described how it supports integration with Python-based backend services.

**Q2. How does the frontend communicate with the FastAPI backend?**

- **Key Points Covered:**
  - Explained how the frontend sends HTTP requests to backend API endpoints.
  - Discussed how API responses provide application data.
  - Described how authentication information is included when accessing protected endpoints.

**Q3. How is user authentication maintained in the frontend?**

- **Key Points Covered:**
  - Explained how browser session information helps maintain authenticated access.
  - Discussed how session credentials are used when making protected API requests.
  - Described how the backend validates sessions before returning protected information.

**Q4. What information is presented through the sales analytics dashboard?**

- **Key Points Covered:**
  - Explained how the dashboard presents sales-related metrics and lead statistics.
  - Discussed visual representations of lead distribution and status information.
  - Described how analytics help users understand sales activity.

**Q5. How should the frontend handle backend errors?**

- **Key Points Covered:**
  - Explained how API response status and error information are checked.
  - Discussed displaying understandable error messages to users.
  - Described how sensitive backend information should not be exposed through the interface.

### 3.5 VINAY REDDY – QA / Test Engineer

**Q1. What is the purpose of regression testing in SalesGenie AI?**

- **Key Points Covered:**
  - Explained how regression testing checks existing functionality after code changes.
  - Discussed identifying unintended effects of new implementations.
  - Described how regression testing supports application stability before release.
  - Highlighted the importance of validating critical application workflows.

**Q2. How can IDOR vulnerabilities be identified during testing?**

- **Key Points Covered:**
  - Explained how to test whether one authenticated user can access another user's records.
  - Discussed changing resource identifiers in API requests.
  - Described how backend ownership and authorization checks should reject unauthorized access.
  - Highlighted the importance of testing access restrictions across user roles.

**Q3. How should CRM integration failure scenarios be tested?**

- **Key Points Covered:**
  - Explained testing provider authentication failures and invalid responses.
  - Discussed simulating network errors and timeout conditions.
  - Described validating retry and failure-handling behavior.
  - Explained the importance of checking synchronization logs for recorded outcomes.

**Q4. What checks are important when testing CSV export functionality?**

- **Key Points Covered:**
  - Explained how to verify exported records and expected fields.
  - Discussed checking CSV formatting and character encoding.
  - Described validating the exclusion of sensitive internal fields.
  - Explained protection against spreadsheet formula injection.

**Q5. What is the importance of User Acceptance Testing (UAT)?**

- **Key Points Covered:**
  - Explained how UAT checks whether application workflows meet user expectations.
  - Discussed validating functionality from the user's perspective.
  - Described how usability and workflow issues can be identified.
  - Highlighted how feedback can guide final application improvements.

## 4. Final Summary

The individual viva assessment evaluated the technical knowledge and project understanding of Team A members during the Infosys Springboard Virtual Internship 7.0.

The assessment covered role-specific technical knowledge, debugging and problem-solving, cross-module architecture understanding, and communication. Each participant was evaluated using questions related to their assigned responsibilities as well as the overall SalesGenie AI application.

The assessment provided an opportunity to review individual understanding of the project's architecture, backend and frontend implementation, database management, AI-assisted functionality, CRM integrations and testing activities.

The consolidated score sheet records the individual viva results and provides a summary of the team's technical understanding across the different project responsibilities.
