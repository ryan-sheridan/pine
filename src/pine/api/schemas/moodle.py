from pydantic import BaseModel


class Course(BaseModel):
    id: int
    fullname: str
    shortname: str


class MoodleInfo(BaseModel):
    name: str
    user_id: int
    courses: list[Course]
