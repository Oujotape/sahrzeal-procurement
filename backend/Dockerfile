FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Dependências primeiro, para aproveitar o cache de camadas do Docker.
COPY pyproject.toml ./
RUN mkdir -p app seeds && touch app/__init__.py seeds/__init__.py \
    && pip install --no-cache-dir .

COPY . .

# Usuário sem privilégios: o processo não roda como root.
RUN useradd --create-home appuser
USER appuser

EXPOSE 8000

# Aplica as migrations e sobe a API.
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
