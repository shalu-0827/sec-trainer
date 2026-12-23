from pydantic import BaseModel, ConfigDict, Field


class Node(BaseModel):
    id: str = Field(min_length=1, max_length=80)
    name: str = Field(min_length=1, max_length=80)
    difficulty: int = Field(ge=1, le=5)
    category: str = ""


class Edge(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    from_: str = Field(alias="from", min_length=1, max_length=80)
    to: str = Field(min_length=1, max_length=80)


class GraphData(BaseModel):
    target: str = Field(min_length=1, max_length=80)
    nodes: list[Node]
    edges: list[Edge]
    scene: str = Field(default="", max_length=40)  # 所属实训场景 id（如 web / intranet / malware）


class DetailResource(BaseModel):
    title: str
    type: str
    url: str
    difficulty: str = ""
    reason: str = ""


class DetailCachePayload(BaseModel):
    knowledge_name: str = Field(min_length=1, max_length=80)
    explanation: str
    resources: list[DetailResource] = []


class ProgressToggle(BaseModel):
    knowledge_id: str = Field(min_length=1, max_length=80)


# 前端编辑依赖边的请求体（from → to）
class EdgePayload(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    from_: str = Field(alias="from", min_length=1, max_length=80)
    to: str = Field(min_length=1, max_length=80)


# 主动学习：用户对一条边的人工判定（correct / wrong）
class EdgeLabelPayload(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    from_: str = Field(alias="from", min_length=1, max_length=80)
    to: str = Field(min_length=1, max_length=80)
    label: str


# AI 答疑的操作日志（只记录问题摘要与回答长度，不落库完整回答）
class TutorLogPayload(BaseModel):
    question: str = Field(min_length=1, max_length=500)
    answer: str = Field(default="", max_length=8000)
    target: str = Field(default="", max_length=80)
    scene: str = Field(default="", max_length=40)


# 注册：用户名 3-32 位，口令 6-64 位
class RegisterPayload(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=6, max_length=64)


# 登录
class LoginPayload(BaseModel):
    username: str
    password: str


# 管理员创建用户（可指定角色）
class CreateUserPayload(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=6, max_length=64)
    role: str = "student"


# 管理员修改用户角色
class RoleUpdatePayload(BaseModel):
    role: str


# 单道单选题（大模型生成、前端回传缓存的格式）
class QuestionInput(BaseModel):
    stem: str
    options: list[str]
    answer: int
    explanation: str = ""
    difficulty: str = ""


# 习题缓存请求体
class ExerciseCachePayload(BaseModel):
    knowledge_name: str = Field(min_length=1, max_length=80)
    scene: str = Field(default="", max_length=40)
    questions: list[QuestionInput]


# 提交一次作答
class ExerciseSubmit(BaseModel):
    question_id: int
    choice: int

