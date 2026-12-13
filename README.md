# PromptForge

PromptForge is a Next.js, React, TypeScript, and PostgreSQL workspace for creating, organizing, rating, and sharing AI prompts.

## Local development

```bash
docker compose up --build
```

Open http://localhost:3000.

To run without Docker:

```bash
npm install
cp .env.example .env
npx prisma generate
npx prisma migrate deploy
npm run db:seed
npm run dev
```

## Features

- Prompt Studio and guided prompt wizards
- Expanded categorized prompt library
- Search, sorting, favorites, preview, and copy
- Prompt versions and current-version selection
- Direct handoff to major AI chat services
- PostgreSQL persistence through Prisma
- Responsive dark interface

## Database

The PostgreSQL schema is managed by Prisma. Create a migration after schema changes:

```bash
npx prisma migrate dev --name describe_change
npx prisma generate
```
