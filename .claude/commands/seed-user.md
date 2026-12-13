
---
description: Seed the development database with realistic test users
argument-hint: "[number-of-users]"
---

# Seed Users

Seed the database with $ARGUMENTS users.
If no argument is provided, create 10 users by default.

## Step 1: Analyze the Project

- Identify the database technology and ORM.
- Inspect the existing User model or schema.
- Identify required fields, relationships and constraints.
- Understand the existing authentication mechanism.
- Check whether a seed script already exists.
- Reuse existing database connections and utilities.

## Step 2: Generate User Data

Generate realistic test users based on the existing schema.

Include applicable fields such as:

- Full name
- Unique email address
- Password
- Phone number
- Username
- Role
- Account status
- Email verification status
- Created and updated timestamps

Follow the existing schema. Do not introduce unnecessary fields.

## Step 3: Implement Seeding

- Reuse the existing seed script if available.
- Otherwise, create a reusable user seed script.
- Hash passwords using the existing authentication mechanism.
- Generate unique email addresses and usernames.
- Respect database constraints and relationships.
- Make the script idempotent wherever possible.
- Use bulk insertion where appropriate.
- Implement proper error handling.
- Close database connections after execution.

## Step 4: Safety Requirements

- Only seed the development or test database.
- Verify the target database before execution.
- Never seed a production database.
- Never delete or overwrite existing users.
- Never expose database credentials.
- Do not create privileged admin accounts unless explicitly requested.
- Do not modify the existing database schema.
- Do not install unnecessary dependencies.
- Use synthetic data rather than real personal information.

## Step 5: Execute and Verify

- Execute the seed script.
- Verify that users were successfully inserted.
- Check for duplicate records and validation errors.
- Report the actual number of users created.
- Report any skipped records or failures.

## Step 6: Final Summary

Provide a concise summary containing:

- Database and ORM used.
- Seed script location.
- Number of users requested.
- Number of users successfully created.
- Number of users skipped or failed.
- Test login credentials for development accounts.
- Command to rerun the seed script.

Do not claim successful seeding unless the database
insertion has been verified.
