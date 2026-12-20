FROM node:22-alpine AS build

WORKDIR /app

COPY package*.json ./
RUN npm ci

COPY . .
ARG VITE_ENVOY_URL=/grpc
ENV VITE_ENVOY_URL=${VITE_ENVOY_URL}
RUN npm run build

# Branche stable récente de nginx : la 1.27 était ancienne (18 failles critiques au scan Docker Scout)
FROM nginx:1.30-alpine

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html

EXPOSE 8080
