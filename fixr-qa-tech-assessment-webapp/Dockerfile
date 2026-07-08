FROM node:20-slim

WORKDIR /app

# Install dependencies first for better layer caching.
COPY package.json package-lock.json ./
RUN npm ci

COPY . .

EXPOSE 3000

# Dev server: forgiving, no build step, and a fine target for browser tests.
# Bind to 0.0.0.0 so the port is reachable from outside the container.
CMD ["npm", "run", "dev", "--", "-H", "0.0.0.0", "-p", "3000"]
