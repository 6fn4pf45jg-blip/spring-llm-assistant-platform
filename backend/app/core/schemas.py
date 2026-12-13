from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2000)


class Source(BaseModel):
    document_id: str
    source: str
    text: str
    score: float | None = None


class AskResponse(BaseModel):
    answer: str
    sources: list[Source]
    selected_model: str
    retrieval_count: int
    latency_ms: float | None = None
    provider: str | None = None
    route_reason: str | None = None
    query_type: str | None = None
    retrieval_only: bool = False


class TicketRequest(BaseModel):
    text: str = Field(min_length=3, max_length=5000)


class TicketResponse(BaseModel):
    priority: str
    confidence: float
    note: str
    probabilities: dict[str, float] | None = None
    latency_ms: float | None = None


class PromptTestRequest(BaseModel):
    question: str
    context: str


class PromptCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    body: str = Field(min_length=1)


class PromptCompareRequest(BaseModel):
    question: str = Field(min_length=3)
    context: str = Field(min_length=1)
    prompt_a: str = Field(min_length=1)
    prompt_b: str = Field(min_length=1)
    gold_answer: str = ""
    relevant_ids: list[str] = Field(default_factory=list)


class RouterPreviewRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2000)


class LoraExperimentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    base_model: str = "Qwen/Qwen2.5-0.5B"
    dataset: str = "Abirate/english_quotes"
    epochs: int = Field(default=1, ge=1, le=10)
    batch_size: int = Field(default=1, ge=1, le=16)
    learning_rate: float = Field(default=2e-4, gt=0)
