# Deploy ujian (langkah dalam nota/nota-deploy-ujian-2026-12-25.md). Dua peringkat: bina skrin pengguna, kemudian pelayan Python sahaja.
FROM node:22-slim AS skrin
WORKDIR /b
COPY web/package.json web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY web/ ./
RUN npm run build

FROM python:3.13-slim
WORKDIR /srv
ENV PYTHONDONTWRITEBYTECODE=1
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY app/ app/
COPY internal/ internal/
COPY docs/ docs/
COPY kb-data/ kb-data/
COPY kb-loader/ kb-loader/
COPY geo-data/ geo-data/
COPY --from=skrin /b/dist web/dist/
CMD ["python3", "-m", "app.mula"]
