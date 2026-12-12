# Debian (glibc) y no Alpine (musl): package-lock.json solo fija los binarios
# nativos de linux-x64-gnu (por ejemplo @rollup/rollup-linux-x64-gnu), así que
# en Alpine `npm ci` no instala el de musl y Vite no arranca. Por lo mismo, la
# imagen solo se construye en hosts x64 (no en arm64) hasta regenerar el
# lockfile con todas las plataformas.
FROM node:22-slim AS deps
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci

FROM deps AS dev
COPY . .
EXPOSE 5173
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]

FROM deps AS build
COPY . .
RUN npm run build

# Producción: nginx sin privilegios sirve el build y proxea la API al backend.
FROM nginxinc/nginx-unprivileged:1.27-alpine AS production
COPY docker/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 8080
