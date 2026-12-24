# Image du frontend (Next.js). Construire depuis la racine : docker build -t ilegale-frontend ./frontend
# L'adresse de l'API est figée dans le JavaScript AU MOMENT DU BUILD (variable NEXT_PUBLIC_*) :
#   docker build --build-arg NEXT_PUBLIC_API_URL=https://api.exemple.fr -t ilegale-frontend ./frontend
# --- Étape 1 : dépendances ---
FROM node:20-alpine AS deps
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci

# --- Étape 2 : build de production ---
FROM node:20-alpine AS builder
WORKDIR /app
ARG NEXT_PUBLIC_API_URL=http://localhost:8000
ENV NEXT_PUBLIC_API_URL=${NEXT_PUBLIC_API_URL} NEXT_OUTPUT=standalone NEXT_TELEMETRY_DISABLED=1
COPY --from=deps /app/node_modules ./node_modules
COPY . .
RUN npm run build

# --- Étape 3 : image finale (serveur autonome de Next.js, utilisateur non-root) ---
FROM node:20-alpine
WORKDIR /app
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 PORT=3000 HOSTNAME=0.0.0.0
COPY --from=builder /app/public ./public
COPY --from=builder --chown=node:node /app/.next/standalone ./
COPY --from=builder --chown=node:node /app/.next/static ./.next/static
USER node
EXPOSE 3000
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD wget -q --spider http://127.0.0.1:3000 || exit 1
CMD ["node", "server.js"]
