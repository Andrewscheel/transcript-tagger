from typing import Literal
from pydantic import BaseModel
from pydantic import ValidationError

class Light(BaseModel):
    colour: Literal["red", "amber", "green"]
    is_flashing: Literal["yes", "no"]

good = {"colour": "red", "is_flashing": "no"}
bad  = {"colour": "purple", "is_flashing": "no"}
try:
    print(Light(**good))
    print(Light(**bad))
except ValidationError as error:
    print(error)