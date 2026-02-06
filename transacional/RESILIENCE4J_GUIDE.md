# Guia de Integração Resilience4j (transacional)

Este arquivo contém trechos de exemplo para integrar Resilience4j ao serviço transacional.

Dependências sugeridas (pom.xml):

```xml
<dependency>
  <groupId>io.github.resilience4j</groupId>
  <artifactId>resilience4j-circuitbreaker</artifactId>
  <version>2.0.2</version>
</dependency>
<dependency>
  <groupId>io.github.resilience4j</groupId>
  <artifactId>resilience4j-retry</artifactId>
  <version>2.0.2</version>
</dependency>
<dependency>
  <groupId>io.github.resilience4j</groupId>
  <artifactId>resilience4j-timelimiter</artifactId>
  <version>2.0.2</version>
</dependency>
<dependency>
  <groupId>io.github.resilience4j</groupId>
  <artifactId>resilience4j-bulkhead</artifactId>
  <version>2.0.2</version>
</dependency>
<dependency>
  <groupId>io.github.resilience4j</groupId>
  <artifactId>resilience4j-micrometer</artifactId>
  <version>2.0.2</version>
</dependency>
```

Exemplo de application.yml config Resilience4j:

```yaml
resilience4j:
  circuitbreaker:
    instances:
      transacionalCB:
        slidingWindowType: COUNT_BASED
        slidingWindowSize: 20
        failureRateThreshold: 50
        waitDurationInOpenState: 10s
  retry:
    instances:
      transacionalRetry:
        maxAttempts: 3
        waitDuration: 1s
  timelimiter:
    instances:
      transacionalTL:
        timeoutDuration: 3s
  bulkhead:
    instances:
      transacionalBH:
        maxConcurrentCalls: 10
        maxWaitDuration: 0
management:
  endpoints:
    web:
      exposure:
        include: prometheus,health,metrics
```

Exemplo de uso (service):

```java
@Service
public class TransacionalService {

    @CircuitBreaker(name = "transacionalCB", fallbackMethod = "fallbackProcessar")
    @Retry(name = "transacionalRetry")
    @Bulkhead(name = "transacionalBH")
    @TimeLimiter(name = "transacionalTL")
    public CompletableFuture<ResponseEntity<?>> processarPagamento(PagamentoRequest req) {
        return CompletableFuture.supplyAsync(() -> {
            // lógica de processamento
            return ResponseEntity.ok("OK");
        });
    }

    private CompletableFuture<ResponseEntity<?>> fallbackProcessar(PagamentoRequest req, Throwable t) {
        return CompletableFuture.completedFuture(ResponseEntity.status(HttpStatus.SERVICE_UNAVAILABLE).body("Serviço temporariamente indisponível"));
    }
}
```

> Observação: verifique compatibilidade das versões do Resilience4j com o Spring Boot (versão atual do projeto: Spring Boot 3.4.x). Ajuste as versões conforme necessário.
