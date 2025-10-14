import httpx
import logging
from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional, Union

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Config(BaseModel):
    base_url: str = Field(default="https://petstore.swagger.io/v2")

class PetstoreAdapter:
    def __init__(self, config: Config):
        self.config = config
        self.client = httpx.AsyncClient(base_url=self.config.base_url)
        self.total_requests = 0
        self.successful_requests = 0
        self.failed_requests = 0

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.client.aclose()

    async def upload_image(self, pet_id: int, additional_metadata: Optional[str] = None, file: Any = None) -> Dict[str, Any]:
        self.total_requests += 1
        try:
            response = await self.client.post(f"/pet/{pet_id}/uploadImage", data={
                "additionalMetadata": additional_metadata,
                "file": file
            })
            response.raise_for_status()
            self.successful_requests += 1
            return response.json()
        except Exception as e:
            self.failed_requests += 1
            logger.error(f"Failed to upload image for pet {pet_id}: {e}")
            raise

    async def add_pet(self, pet_data: Dict[str, Any]) -> Dict[str, Any]:
        self.total_requests += 1
        try:
            response = await self.client.post("/pet", json=pet_data)
            response.raise_for_status()
            self.successful_requests += 1
            return response.json()
        except Exception as e:
            self.failed_requests += 1
            logger.error(f"Failed to add pet: {e}")
            raise

    async def update_pet(self, pet_data: Dict[str, Any]) -> Dict[str, Any]:
        self.total_requests += 1
        try:
            response = await self.client.put("/pet", json=pet_data)
            response.raise_for_status()
            self.successful_requests += 1
            return response.json()
        except Exception as e:
            self.failed_requests += 1
            logger.error(f"Failed to update pet: {e}")
            raise

    async def find_by_status(self, status: str) -> List[Dict[str, Any]]:
        self.total_requests += 1
        try:
            response = await self.client.get("/pet/findByStatus", params={"status": status})
            response.raise_for_status()
            self.successful_requests += 1
            return response.json()
        except Exception as e:
            self.failed_requests += 1
            logger.error(f"Failed to find pets by status {status}: {e}")
            raise

    async def find_by_tags(self, tags: str) -> List[Dict[str, Any]]:
        self.total_requests += 1
        try:
            response = await self.client.get("/pet/findByTags", params={"tags": tags})
            response.raise_for_status()
            self.successful_requests += 1
            return response.json()
        except Exception as e:
            self.failed_requests += 1
            logger.error(f"Failed to find pets by tags {tags}: {e}")
            raise

    async def get_pet_by_id(self, pet_id: int) -> Dict[str, Any]:
        self.total_requests += 1
        try:
            response = await self.client.get(f"/pet/{pet_id}")
            response.raise_for_status()
            self.successful_requests += 1
            return response.json()
        except Exception as e:
            self.failed_requests += 1
            logger.error(f"Failed to get pet by ID {pet_id}: {e}")
            raise

    async def update_pet_with_form(self, pet_id: int, name: Optional[str] = None, status: Optional[str] = None) -> None:
        self.total_requests += 1
        try:
            response = await self.client.post(f"/pet/{pet_id}", data={
                "name": name,
                "status": status
            })
            response.raise_for_status()
            self.successful_requests += 1
        except Exception as e:
            self.failed_requests += 1
            logger.error(f"Failed to update pet with form data for pet ID {pet_id}: {e}")
            raise

    async def delete_pet(self, pet_id: int, api_key: Optional[str] = None) -> None:
        self.total_requests += 1
        try:
            response = await self.client.delete(f"/pet/{pet_id}", headers={"api_key": api_key} if api_key else {})
            response.raise_for_status()
            self.successful_requests += 1
        except Exception as e:
            self.failed_requests += 1
            logger.error(f"Failed to delete pet ID {pet_id}: {e}")
            raise

    async def get_inventory(self) -> Dict[str, int]:
        self.total_requests += 1
        try:
            response = await self.client.get("/store/inventory")
            response.raise_for_status()
            self.successful_requests += 1
            return response.json()
        except Exception as e:
            self.failed_requests += 1
            logger.error(f"Failed to get inventory: {e}")
            raise

    async def place_order(self, order_data: Dict[str, Any]) -> Dict[str, Any]:
        self.total_requests += 1
        try:
            response = await self.client.post("/store/order", json=order_data)
            response.raise_for_status()
            self.successful_requests += 1
            return response.json()
        except Exception as e:
            self.failed_requests += 1
            logger.error(f"Failed to place order: {e}")
            raise

def get_petstore_adapter() -> PetstoreAdapter:
    config = Config()
    return PetstoreAdapter(config)

__all__ = ["Config", "PetstoreAdapter", "get_petstore_adapter"]