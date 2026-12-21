from pydantic import BaseModel, Field
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent

class LLMConfig(BaseModel):
    base_url: str
    api_key: str
    model: str
    temperature: float
    timeout: int
    max_workers: int

class TelegramConfig(BaseModel):
    bot_token: str
    chat_id: str
    proxy: str | None = Field(default="http://127.0.0.1:7890")

class Config(BaseModel):
    '''
    from config.json
    '''
    eudic_token: str
    category_id: str
    category_name: str
    clean_method: str = Field(default="spacy")
    eudic_proxy: str | None = Field(default="http://127.0.0.1:7890")
    llm_config: LLMConfig
    telegram: TelegramConfig | None = None
    
    '''
    project intel
    '''
    workspace: Path = Field(default=PROJECT_ROOT)
    inbox: Path = Field(default=PROJECT_ROOT / "inbox")
    output: Path = Field(default=PROJECT_ROOT / "output")
    archive: Path = Field(default=PROJECT_ROOT / "archive")

_json_path = PROJECT_ROOT / "config" / "config.json"

with open(_json_path, "r", encoding="utf-8") as f:
    config = Config.model_validate_json(f.read())
    
if __name__ == "__main__":
    print(f"项目根目录为 {config.workspace}")
