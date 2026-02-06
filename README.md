## Testes de Resiliência
Adicionamos artefatos para facilitar os testes de resiliência:

- `testecarga/locustfile.py` — script Locust para simular carga contra os endpoints transacionais.
- `docker-compose.resilience.yml` — exemplo de compose que sobe Kafka, Redis, serviços e exposições de métricas.
- `proativo/` — cliente Python atualizado com retries (tenacity), circuit breaker (pybreaker) e métricas Prometheus.
- `transacional/RESILIENCE4J_GUIDE.md` — guia com snippets para integrar Resilience4j no serviço transacional (ex.: circuit breaker, retry, timelimiter, bulkhead).

Como rodar (exemplo rápido):

1. Subir os serviços de dependência:

   docker compose -f docker-compose.resilience.yml up -d --build

2. Rodar Locust:

   cd testecarga
   locust -f locustfile.py --host http://localhost:8081

3. Ver métricas do proativo em: http://localhost:8000
4. Prometheus: http://localhost:9090, Grafana: http://localhost:3000, Kafdrop: http://localhost:9000

Próximos passos recomendados (PR checklist):
- Aplicar Resilience4j diretamente no `transacional` (pom + código) e expor métricas via Micrometer.
- Implementar DLQ para mensagens Kafka e testar idempotência.
- Adicionar jobs de chaos (Toxiproxy / Chaos Toolkit) para testes automatizados.
