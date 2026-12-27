FROM node:22-slim AS ui
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY *.tsx index.html style.css tsconfig.json vite.config.js ./
RUN npm test && npm run build

FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home sieve && mkdir /app/.sieve && chown sieve /app/.sieve
COPY *.py pytest.ini ./
COPY --from=ui /app/dist ./dist
USER sieve
ENV PYTHONDONTWRITEBYTECODE=1
CMD ["python","sieve.py","serve"]

