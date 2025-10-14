from locust import HttpUser, task, between
import hashlib
import random


QUERIES = [
    ("ebay", "gift ideas for dad fishing"),
    ("shopify", "gift set skincare"),
    ("amazon", "gaming laptop for teenager"),
]


def client_hash(seed: str) -> str:
    return hashlib.sha1(seed.encode("utf-8")).hexdigest()


class SuggestionsUser(HttpUser):
    wait_time = between(0.05, 0.2)

    @task(5)
    def warm_cache(self):
        plat, q = random.choice(QUERIES)
        headers = {"X-Client-Hash": client_hash("warm-seed-" + plat)}
        self.client.post(f"/api/v1/suggestions?platform={plat}", json={"query": q, "page_size": 3, "language": "en"}, headers=headers)

    @task(1)
    def random_cold(self):
        plat = random.choice(["ebay","shopify","amazon"])
        q = f"random gift {random.randint(1,100000)}"
        headers = {"X-Client-Hash": client_hash("cold-seed-" + str(random.randint(1,1000)))}
        self.client.post(f"/api/v1/suggestions?platform={plat}", json={"query": q, "page_size": 3, "language": "en"}, headers=headers)

