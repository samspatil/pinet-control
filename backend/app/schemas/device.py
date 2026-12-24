from pydantic import BaseModel, Field


class Device(BaseModel):
    mac: str = Field(min_length=17, max_length=17)
    ip: str | None = None
    name: str | None = None
    connected: bool
    signal_dbm: int | None = None
