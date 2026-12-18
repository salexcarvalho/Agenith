FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:1.27-alpine
# The published nginx alpine tag lags Alpine's own security updates: a trivy scan of this image on
# 2026-08-23 reported CVE-2026-31789 as CRITICAL in libssl3/libcrypto3, with a fix already
# available in 3.3.7-r0. The base tag is only rebuilt when nginx itself is released, so upgrading
# the OS packages at build time is what actually gets the patch in. Cheap and idempotent.
RUN apk --no-cache upgrade
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
