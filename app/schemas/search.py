from pydantic import BaseModel, Field
# basemodel - A base class for creating Pydantic models, which are used for data validation and serialization.
# Field - A function used to define additional metadata and validation rules for model fields.
# basemodel- What fields should exist?
# Field - What are the rules for those fields?
class SearchRequest(BaseModel):
    query: str = Field(min_length=3)
    top_k: int = Field(default=5, ge=1, le=20)