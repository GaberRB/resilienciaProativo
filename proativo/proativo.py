# name=proativo/proativo.py url=https://github.com/GaberRB/resilienciaProativo/blob/011cf90d260d8be629e3c5bd5622e694fc7bf0e8/proativo/proativo.py
from kafka import KafkaConsumer
import redis
import json
import logging
import os
import requests
import time
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from pybreaker import CircuitBreaker
from prometheus_client import start_http_server, Counter, Histogram

# Metrics
REQUESTS = Counter('proativo_requests_total', 'Total outgoing requests to intermitente')
FAILED = Counter('proativo_failed_total', 'Total failed requests to intermitente')
RETRIES = Counter('proativo_retries_total', 'Total retries performed')
REQUEST_LATENCY = Histogram('proativo_request_latency_seconds', 'Latency of outgoing requests')
CIRCUIT_OPEN = Counter('proativo_circuit_open_total', 'Times circuit opened')

# Expose metrics endpoint
METRICS_PORT = int(os.environ.get('METRICS_PORT', 8000))
start_http_server(METRICS_PORT)

# Circuit breaker
circuit = CircuitBreaker(fail_max=int(os.environ.get('CIRCUIT_FAIL_MAX', 5)), reset_timeout=int(os.environ.get('CIRCUIT_RESET', 10)))

KAFKA_SERVER = os.environ.get("KAFKA_URL", "kafka1:19091")
KAFKA_TOPIC = os.environ.get("KAFKA_TOPIC", "topico_proativo")
REDIS_HOST = os.environ.get("REDIS_HOST", "redis")
REDIS_PORT = int(os.environ.get("REDIS_PORT", 6379))
INTERMITENTE_URL = os.environ.get("INTERMITENTE_URL", "http://app-intermitente:8080/pagamentos/pagar")

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

redis_client = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)

consumer = KafkaConsumer(
    KAFKA_TOPIC,
    bootstrap_servers=[KAFKA_SERVER],
    value_deserializer=lambda m: json.loads(m.decode('utf-8')),
    group_id="grupo_proativo",
    auto_offset_reset='earliest'
)

logging.info("📨 Consumidor Kafka iniciado. Aguardando mensagens...")


@circuit
@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10), retry=retry_if_exception_type(Exception))
def call_intermitente(payload, timeout=5):
    """Chama o serviço intermitente com retries e circuito."""
    REQUESTS.inc()
    start = time.time()
    try:
        resp = requests.post(INTERMITENTE_URL, json=payload, timeout=timeout)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        RETRIES.inc()
        logging.warning(f"Erro ao chamar intermitente: {e}")
        raise
    finally:
        elapsed = time.time() - start
        REQUEST_LATENCY.observe(elapsed)


def process_message(msg_value):
    try:
        with circuit:
            result = call_intermitente(msg_value)
            logging.info(f"Chamada bem sucedida para intermitente: {result}")
    except Exception as e:
        FAILED.inc()
        logging.error(f"Falha ao processar mensagem: {e}")
        # fallback: salvar no Redis para reprocessamento assíncrono
        try:
            key = f"reprocess:{int(time.time()*1000)}"
            redis_client.set(key, json.dumps(msg_value))
            logging.info(f"Mensagem salva para reprocessamento em Redis com chave {key}")
        except Exception as redis_e:
            logging.error(f"Erro ao salvar fallback no Redis: {redis_e}")


def consume_loop():
    for message in consumer:
        try:
            value = message.value
            logging.info(f"Mensagem recebida: {value}")
            process_message(value)
        except Exception as e:
            logging.exception(f"Erro no loop do consumidor: {e}")


if __name__ == '__main__':
    logging.info("Iniciando loop de consumo proativo")
    consume_loop()