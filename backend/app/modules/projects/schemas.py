from pydantic import BaseModel, Field
from pydantic import EmailStr


class CreateProjectRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class ProjectItem(BaseModel):
    id: int
    name: str
    role: str


class AddProjectMemberRequest(BaseModel):
    email: EmailStr
    role: str = Field(pattern="^(owner|editor|viewer)$")


class UpdateProjectMemberRoleRequest(BaseModel):
    role: str = Field(pattern="^(owner|editor|viewer)$")


class ProjectMemberItem(BaseModel):
    user_id: int
    email: EmailStr
    role: str
