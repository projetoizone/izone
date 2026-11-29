# syntax=docker/dockerfile:1

# Imagem do site para produção: o Django roda no gunicorn e o WhiteNoise serve os arquivos
# estáticos. Configure com as mesmas variáveis do .env.example; DJANGO_SECRET_KEY e
# DJANGO_ALLOWED_HOSTS são obrigatórias.

FROM python:3.13-slim AS build

COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/opt/venv

WORKDIR /app

# as dependências antes do código, para que mudar o código não reinstale tudo
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    uv sync --locked --no-dev --no-install-project

COPY . .

# a chave só serve para o collectstatic carregar as configurações; não vai para a imagem
RUN DJANGO_SECRET_KEY=collectstatic-only /opt/venv/bin/python manage.py collectstatic --noinput


FROM python:3.13-slim

ENV PATH=/opt/venv/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATABASE_URL=sqlite:////app/data/db.sqlite3

RUN useradd --system --uid 10001 --no-create-home izone

WORKDIR /app

COPY --from=build /opt/venv /opt/venv
COPY --from=build /app /app

# o código fica só para leitura; o banco SQLite fica em /app/data, a única pasta gravável
RUN mkdir /app/data && chown izone /app/data

USER izone

EXPOSE 8000

# PORT vem do serviço de hospedagem; WEB_CONCURRENCY escolhe o número de processos do gunicorn.
# Sem o socket de controle do gunicorn, que ficaria numa pasta pessoal que o usuário não tem.
CMD ["sh", "-c", "python manage.py migrate --noinput && exec gunicorn config.wsgi --bind 0.0.0.0:${PORT:-8000} --threads 4 --no-control-socket --access-logfile -"]
