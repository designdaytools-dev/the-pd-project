FROM node:22-alpine

WORKDIR /app

RUN npm install -g pnpm@11.15.1

COPY frontend/package.json frontend/pnpm-lock.yaml frontend/pnpm-workspace.yaml ./
RUN pnpm install --frozen-lockfile

COPY frontend/ ./
COPY scripts/eslint-compact.cjs /app/scripts/eslint-compact.cjs

EXPOSE 3000

CMD ["pnpm", "dev", "--hostname", "0.0.0.0", "--port", "3000"]
