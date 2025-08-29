from pydantic import BaseModel, Field
import os

class Settings(BaseModel):
    control_db_url: str = Field(default=os.getenv('CONTROL_DB_URL', 'sqlite:///control.db'))
    default_row_limit: int = Field(default=int(os.getenv('ROW_LIMIT', '10000')))
    default_timeout_s: int = Field(default=int(os.getenv('TIMEOUT_S', '60')))
    enable_stacked_view: bool = Field(default=True)
    ollama_url: str | None = Field(default=os.getenv('OLLAMA_URL'))
    ollama_model: str = Field(default=os.getenv('OLLAMA_MODEL', 'llama3:instruct'))

    @staticmethod
    def load() -> "Settings":
        return Settings()
