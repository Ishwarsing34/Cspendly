
---
description: Generate a detailed technical specification for a requested feature
argument-hint: "[feature-description]"
---

# Create Feature Specification

Create a comprehensive technical specification for the following feature:

$ARGUMENTS

If no feature description is provided, ask the user
what feature they want to build.

## Step 1: Understand the Requirements

- Analyze the requested feature.
- Understand the business problem it solves.
- Identify functional and non-functional requirements.
- Identify the target users and use cases.
- Ask clarifying questions if critical requirements
  are missing or ambiguous.
- Do not make unnecessary assumptions.

## Step 2: Analyze the Existing Codebase

- Read CLAUDE.md and applicable project rules.
- Understand the existing architecture and tech stack.
- Identify relevant files, modules and components.
- Inspect existing database schemas and API endpoints.
- Identify reusable components, services and utilities.
- Check existing authentication and authorization.
- Identify dependencies and potential conflicts.
- Follow existing project conventions.

## Step 3: Evaluate Implementation Approaches

- Identify possible implementation approaches.
- Evaluate their advantages and disadvantages.
- Consider scalability, security and maintainability.
- Select the most appropriate approach.
- Explain the reasoning behind the selection.
- Avoid unnecessary complexity and overengineering.

## Step 4: Generate the Specification

Create a Markdown specification containing the
following sections where applicable.

# Feature: [Feature Name]

## 1. Overview

- Feature description
- Business problem
- Proposed solution
- Expected outcome

## 2. Goals and Non-Goals

- What the feature should achieve
- What is outside the scope of this feature

## 3. User Stories

Use the following format:

As a [user type],
I want [functionality],
so that [benefit].

## 4. Functional Requirements

- Required functionality
- User interactions
- Business rules
- Input and output requirements

## 5. Non-Functional Requirements

- Performance
- Scalability
- Security
- Accessibility
- Reliability
- Maintainability

## 6. Technical Architecture

- Proposed architecture
- Component responsibilities
- Data flow
- Integration with existing systems
- Architecture diagrams using Mermaid where useful

## 7. Database Design

- New tables or collections
- Changes to existing schemas
- Relationships
- Indexes and constraints
- Migration strategy
- Data integrity considerations

## 8. API Design

For each required endpoint, document:

- HTTP method
- Endpoint path
- Description
- Authentication and authorization
- Request parameters and body
- Response structure
- Validation rules
- Error responses
- HTTP status codes

## 9. Frontend Design

- Required pages and components
- Component hierarchy
- State management
- User interaction flows
- Loading states
- Error states
- Empty states
- Responsive behavior
- Accessibility requirements

## 10. Backend Design

- Services and business logic
- Controllers and routes
- Middleware
- Background jobs
- Caching strategy
- Event-driven communication, if required
- Error handling
- Logging and observability

## 11. Security Considerations

- Authentication
- Authorization
- Input validation
- Rate limiting
- Sensitive data protection
- Potential vulnerabilities
- Abuse prevention

## 12. Edge Cases and Failure Scenarios

- Invalid inputs
- Network failures
- Database failures
- Concurrent requests
- Duplicate requests
- Unauthorized access
- External service failures
- Recovery strategies

## 13. Implementation Plan

Divide implementation into logical phases.

For every phase, include:

- Tasks to complete
- Files to create
- Files to modify
- Dependencies
- Expected outcomes

Use Markdown checkboxes for actionable tasks.

## 14. Testing Strategy

- Unit tests
- Integration tests
- End-to-end tests
- Security tests
- Performance tests, where relevant
- Edge case validation

## 15. Acceptance Criteria

Define specific, measurable and testable conditions
that must be satisfied before the feature is
considered complete.

## 16. Risks and Trade-offs

- Technical risks
- Architectural trade-offs
- Dependencies and limitations
- Potential mitigation strategies

## 17. Assumptions and Open Questions

- Explicit assumptions
- Unresolved requirements
- Decisions requiring user approval

## 18. Definition of Done

- All functional requirements implemented.
- Acceptance criteria satisfied.
- Relevant tests passing.
- Linting and type checking passing.
- Security requirements satisfied.
- Documentation updated.
- No unrelated functionality broken.

## Step 5: Save the Specification

- Create the .claude/specs/ directory if it does not exist.
- Generate a descriptive kebab-case filename.
- Save the specification as:

  .claude/specs/<feature-name>.md

- Include the following metadata at the top:

  - Feature name
  - Created date
  - Last updated date
  - Status: Draft
  - Version: 1.0

- If a specification already exists for the same
  feature, ask whether to update it or create a
  new version.
- Never silently overwrite existing specifications.

## Step 6: Present the Summary

After creating the specification, report:

- Feature name
- Specification file path
- Proposed technical approach
- Major architectural decisions
- Estimated implementation complexity
- Dependencies
- Important risks
- Open questions requiring approval

## Strict Rules

- This command is for specification creation only.
- Do not implement the feature.
- Do not modify application source code.
- Do not install dependencies.
- Do not execute database migrations.
- Do not modify existing database records.
- Do not commit or push changes.
- Do not fabricate existing APIs, files or schemas.
- Clearly distinguish existing functionality from
  proposed functionality.
- Include only sections relevant to the feature.
- Keep the specification proportional to the
  complexity of the feature.
- Wait for explicit user approval before implementation.
