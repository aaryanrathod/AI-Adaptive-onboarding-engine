# Stage 1 — Build the React/Vite app
FROM node:20-alpine AS builder

WORKDIR /app

# Copy package files and install dependencies (layer caching)
COPY package.json package-lock.json* ./
RUN npm install

# Copy all frontend source files
COPY . .

# Build the production bundle — outputs to /app/dist
RUN npm run build

# Stage 2 — Serve with nginx
FROM nginx:alpine

# Copy built static files from builder stage
COPY --from=builder /app/dist /usr/share/nginx/html

# Copy custom nginx configuration
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
