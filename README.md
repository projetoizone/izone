# izone

A documentação do projeto de MAC0332 (arquitetura, diagramas uml, plano e relatório de testes, refatorações, relatório final e roteiro da apresentação) está em [`docs/ES/`](docs/ES/README.md).

A documentação do projeto de MAC0413 (diagramas uml, relatório de boas práticas, relatório de conceitos, relatório de padrões, relatório de testes) está em [`docs/TAPOO/`](docs/TAPOO/README.md).

## Testes

```sh
uv run coverage run manage.py test   # roda os testes medindo a cobertura
uv run coverage report               # resumo no terminal
uv run coverage html                 # relatório completo em htmlcov/index.html
node --test --experimental-test-coverage apps/spelling/tests_js/*.test.mjs # roda testes js 
```

O CI (`.github/workflows/ci.yml`) roda esses comandos em cada pull request e em cada push na `main`. O resumo da cobertura aparece na página de cada execução, e o relatório completo fica disponível para download como `coverage-html`.

## Imagem Docker

O `Dockerfile` monta a imagem do site para produção: o Django roda no gunicorn e o WhiteNoise serve os arquivos estáticos. Para testar a imagem localmente:

```sh
docker build -t izone .
docker run --rm -p 8000:8000 -e DJANGO_SECRET_KEY=qualquer-chave -e DJANGO_ALLOWED_HOSTS=localhost izone
```

e abra http://localhost:8000/learning/. A imagem aceita as mesmas variáveis do `.env.example`, mais `PORT` (a porta, 8000 se não vier) e `WEB_CONCURRENCY` (o número de processos do gunicorn, 1 se não vier). O container roda as migrações ao iniciar. Sem `DATABASE_URL`, o banco é um SQLite dentro do container, que se perde quando o container é recriado.

O CI monta a imagem e testa o container em cada pull request. Em cada push na `main`, depois que os testes e o container passam, ele publica a imagem em `ghcr.io/projetoizone/izone`, com as tags `sha-<commit>` e `latest`.

## Acessibilidade (pa11y-ci)

Com o servidor Django em execução (`uv run python manage.py runserver 127.0.0.1:8000`):

```sh
npx pa11y-ci --config .pa11yci.json --json > pa11y-report.json
uv run python scripts/pa11y_report.py pa11y-report.json pa11y-report
```

## Uso de Inteligência Artificial

Durante o desenvolvimento e a documentação do projeto, ferramentas de Inteligência Artificial (modelos de linguagem / assistentes de código) foram utilizadas como apoio para:

- Revisão de código e identificação de melhorias de acessibilidade (WCAG 2.2) e manutenibilidade;
- Apoio na escrita e reorganização de testes automatizados e na configuração da auditoria com `pa11y-ci` no CI;
- Revisão técnica de documentação e geração inicial de diagramas Mermaid/UML.

Todas as sugestões geradas foram analisadas, adaptadas e validadas manualmente pela equipe antes da integração na branch `main`, mediante execução dos testes automatizados (`manage.py test` e `coverage`), auditoria automática (`pa11y-ci`), roteiros manuais em navegador e revisão por pull request.
