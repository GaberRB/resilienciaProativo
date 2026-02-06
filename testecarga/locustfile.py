# name=testecarga/locustfile.py
from locust import HttpUser, task, between
import random

class PagamentoUser(HttpUser):
    wait_time = between(0.1, 1.0)

    @task(5)
    def operacao_kafka(self):
        payload = {"valor": round(random.uniform(50,500),2), "pagador":"clienteX", "beneficiario":"empresaY"}
        with self.client.post("/transacional/operacaoKafka", json=payload, catch_response=True, timeout=10) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Status {response.status_code}")
