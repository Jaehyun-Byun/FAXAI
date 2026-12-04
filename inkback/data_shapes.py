# (2026-12-04) @Jaehyun-Byun 실행 폴더에 오가는 파일과 재료(가족, 시험 편지)의 모양을 한곳에 정해 둔 파일입니다. 칸이 틀리면 여기서 바로 걸립니다.

"""
파일 모양 사전

재료
  Data_families(demo)/<id>_<이름>/    profile.json + voice.json + memories.json  ->  Family
  Sample_input_letters/<id>_<제목>.txt  머리말과 본문 (같은 이름의 사진이 있으면 사진 편지)  ->  LetterFile

실행 폴더 (out/runs/<실행 이름>/)
  부르는 쪽(simulate, studio, 서버)이 넣는 것: request.json, family.json, letter_in.txt 또는 fax_in.*
  엔진이 만드는 것: letter.json -> persona.json -> memories.json -> prompt.txt -> draft.json -> reply.json -> letter.png
                    (손글씨 렌더가 생기기 전까지는 대역이 letter.png 대신 reply.md를 만든다)
  자동 기록: run.json

칸 이름은 서버(services/api)의 family, memory 표와 맞춘다.
  parent_name, parent_birth_date, child_name, child_birth_date, source_date, source_text
"""

from datetime import date, datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

import config

Effort = Literal["low", "medium", "high", "xhigh", "max"]


class Shape(BaseModel):
    """모든 모양의 바탕. 모르는 칸이 들어오면 오타로 보고 막는다."""

    model_config = ConfigDict(extra="forbid")


# ---------------- 재료: 가족 (Data_families(demo)/<id>_<이름>/) ----------------


class LifeStage(Shape):
    """나이대별 삶: 그 나이에 어디서 무엇을 하며 지냈나."""

    age_from: int = Field(ge=0, le=130)
    age_to: int = Field(ge=0, le=130)
    place: str = Field(min_length=1)
    doing: str = Field(min_length=1)

    @model_validator(mode="after")
    def _check(self):
        if self.age_from > self.age_to:
            raise ValueError(f"age_from({self.age_from})이 age_to({self.age_to})보다 크다")
        return self


class Voice(Shape):
    """말투 (voice.json): 답장의 호칭, 어미, 말버릇, 특징, 예시 문장."""

    address: str = Field(min_length=1, description='자녀를 부르는 말, 예: "민지야"')
    endings: list[str] = []
    habit: str = ""
    notes: str = ""
    samples: list[str] = []


class Card(Shape):
    """기억 카드 한 장 (memories.json의 한 칸)."""

    id: str = Field(min_length=1, description='카드 이름, 예: "m_017"')
    age: int = Field(ge=0, le=130, description="그 일이 있었을 때 부모 나이")
    event: str = Field(min_length=1, description="무슨 일이 있었나 (한 줄)")
    feeling: str = ""
    source_date: date | None = None  # 서버 memory 칸과 같은 이름: 언제 남긴 기록인가
    source_text: str = ""  # 서버 memory 칸과 같은 이름: 기록 원문


class Family(Shape):
    """가족 한 쌍: 답장을 쓰는 부모와 편지를 보내는 자녀.

    Data_families(demo)/<id>_<이름>/ 폴더의 세 파일을 합친 모양이고,
    실행 폴더에는 그 순간의 사본(family.json)으로 들어간다.
    """

    family_id: str = Field(min_length=1)
    parent_name: str = Field(min_length=1)
    relation: str = Field(min_length=1, description='자녀가 부모를 부르는 말, 예: "엄마"')
    parent_birth_date: date
    death_age: int | None = Field(default=None, ge=0, le=130, description="돌아가셨으면 그때 나이, 살아 계시면 null")
    child_name: str = Field(min_length=1)
    child_birth_date: date | None = None
    life: list[LifeStage] = []
    voice: Voice
    memories: list[Card] = []

    @model_validator(mode="after")
    def _check(self):
        if self.child_birth_date and self.child_birth_date <= self.parent_birth_date:
            raise ValueError("자녀 생일이 부모 생일보다 빠르다")
        ids = [card.id for card in self.memories]
        repeated = sorted({card_id for card_id in ids if ids.count(card_id) > 1})
        if repeated:
            raise ValueError(f"기억 카드 id가 겹친다: {', '.join(repeated)}")
        return self

    def child_age_on(self, day: date) -> int | None:
        """그날 자녀의 만 나이. 자녀 생일을 모르면 None."""
        born = self.child_birth_date
        if born is None:
            return None
        return day.year - born.year - ((day.month, day.day) < (born.month, born.day))


# ---------------- 재료: 시험 편지 (Sample_input_letters/<id>_<제목>.txt) ----------------


class LetterFile(Shape):
    """시험 편지 한 통. 같은 이름의 사진이 있으면 사진 편지가 되고, 본문은 정답 글이 된다."""

    letter_id: str = Field(min_length=1, description='파일 이름 앞부분, 예: "s01"')
    title: str = ""
    family_id: str = Field(min_length=1)
    child_age: int = Field(ge=1, le=130)
    avoid: list[str] = []  # 답장에 나오면 안 되는 말 (그 시절에 없던 말)
    text: str = ""
    photo: Path | None = None

    @model_validator(mode="after")
    def _check(self):
        if not self.text and self.photo is None:
            raise ValueError("본문도 사진도 없다")
        return self


# ---------------- 실행 폴더: 부르는 쪽이 넣는 것 ----------------


class Settings(Shape):
    """실행마다 고르는 손잡이. 비워 두면 config(.env)의 기본값을 쓴다."""

    reply_prompt: str = Field(default_factory=lambda: config.PROMPT_TEMPLATE, description="reply_prompts/ 안의 답장 지시서")
    effort: Effort = Field(
        default_factory=lambda: config.GENERATE_EFFORT, validate_default=True, description="답장을 쓸 때 생각 깊이"
    )
    fake: bool = Field(default=False, description="가짜 모드: Claude 대신 정해 둔 예시 답을 쓴다 (API 키, 비용 없이 흐름 시험)")


class Request(Shape):
    """request.json (주문서): 어느 가족의 몇 살 자녀가, 언제, 어떤 설정으로 답장을 받나."""

    family_id: str = Field(min_length=1)
    child_age: int = Field(ge=1, le=130)
    sent_on: date = Field(default_factory=date.today, description="자녀가 편지를 보낸 날")
    source: Literal["studio", "sim", "fax", "test"] = "studio"
    letter_id: str = ""  # 시험 편지에서 왔으면 "s01", 팩스면 "fax17" 같은 이름
    avoid: list[str] = []  # 답장에 나오면 안 되는 말. 엔진은 보지 않고 자동 점검(reply_checks.py)만 쓴다
    settings: Settings = Field(default_factory=Settings)


# ---------------- 실행 폴더: 엔진이 만드는 것 ----------------


class Letter(Shape):
    """letter.json: 자녀 편지를 글자로 옮긴 것."""

    text: str = Field(min_length=1)
    method: Literal["typed", "ocr"] = "typed"  # 글로 받았나, 사진에서 읽었나
    unclear: list[str] = []  # 사진에서 읽기 어려웠던 곳 (글로 받은 편지는 비어 있다)


class Persona(Shape):
    """persona.json: 몇 년도, 몇 살의 부모가 답장을 쓰나."""

    family_id: str
    child_name: str
    child_age: int
    parent_age: int
    year: int
    mode: Literal["기억", "가정"]  # 가정: 자녀 나이가 부모가 산 나이를 넘어, 살아 있었다면을 그린다


class FoundCard(Card):
    """기억 검색이 고른 카드. 편지와 얼마나 비슷한지(score)가 붙는다."""

    score: float | None = None


class Memories(Shape):
    """memories.json: 이번 답장에 꺼낼 기억 카드."""

    method: str = ""  # 어떻게 골랐나, 예: "나이 23~27, 비슷한 순 5장"
    top_k: list[FoundCard] = []


class Draft(Shape):
    """답장 초안. 이 모양을 벗어난 답은 API가 막는다."""

    body: str = Field(description="편지 본문. 머리말, 서명, P.S. 제외")
    ps: str = Field(description="P.S. 질문 한 문장")
    cited: list[str] = Field(description="본문에서 꺼낸 기억 카드 id 목록")


class Reply(Draft):
    """reply.json: 근거 검증을 거친 답장."""

    removed: list[str] = Field(default=[], description="기억 카드에 없어 지운 문장")


# ---------------- 실행 폴더: 자동 기록 ----------------


class Call(Shape):
    """Claude 호출 한 번: 실제로 답한 모델과 토큰 수."""

    model: str = ""
    input_tokens: int = 0
    output_tokens: int = 0


class StepLog(Shape):
    """단계 하나의 마지막 실행 결과."""

    name: str
    status: Literal["done", "not_built", "missing_input", "error"]
    message: str = ""
    output: str = ""  # 만든 파일 이름 (대역은 OUTPUT과 다른 파일을 만들 수 있다)
    stand_in: bool = False  # 아직 없는 단계 대신 대역이 돌았나
    seconds: float = 0
    at: datetime
    calls: list[Call] = []


class RunLog(Shape):
    """run.json: 엔진이 자동으로 남기는 실행 기록. 단계 번호마다 마지막 결과가 남는다."""

    run_id: str
    created_at: datetime
    steps: dict[str, StepLog] = {}


# 실행 폴더의 파일 이름과 모양. 여기 없는 파일(prompt.txt, letter.png 등)은 모양 검사를 하지 않는다.
RUN_FILES: dict[str, type[Shape]] = {
    "request.json": Request,
    "family.json": Family,
    "letter.json": Letter,
    "persona.json": Persona,
    "memories.json": Memories,
    "draft.json": Draft,
    "reply.json": Reply,
    "run.json": RunLog,
}

# 부르는 쪽이 실행을 만들 때 넣는 파일. "a|b"는 둘 중 하나.
CALLER_FILES = ("request.json", "family.json", "letter_in.txt|fax_in.*")

# 사진 편지(fax_in.*)로 받는 파일 종류. 서버 팩스는 PDF나 TIFF로 들어온다.
FAX_SUFFIXES = (".jpg", ".jpeg", ".png", ".pdf", ".tif", ".tiff")


# ---------------- 오류를 사람 말로 ----------------

_MESSAGES = {
    "missing": "칸이 없다",
    "extra_forbidden": "모르는 칸이다 (오타인지 보고, 새 칸이면 data_shapes.py에 먼저 넣는다)",
    "string_type": "글자여야 한다",
    "string_too_short": "비어 있으면 안 된다",
    "int_type": "정수여야 한다",
    "int_parsing": "정수여야 한다",
    "int_from_float": "정수여야 한다",
    "float_parsing": "숫자여야 한다",
    "bool_parsing": "true나 false여야 한다",
    "list_type": "목록 [...]이어야 한다",
    "dict_type": "{...} 묶음이어야 한다",
    "model_type": "{...} 묶음이어야 한다",
    "date_from_datetime_parsing": "날짜(YYYY-MM-DD)여야 한다",
    "date_parsing": "날짜(YYYY-MM-DD)여야 한다",
    "date_type": "날짜(YYYY-MM-DD)여야 한다",
    "datetime_parsing": "날짜와 시각이어야 한다",
    "json_invalid": "JSON 형식이 틀렸다 (쉼표, 따옴표, 괄호를 본다)",
    "greater_than_equal": "값이 너무 작다",
    "less_than_equal": "값이 너무 크다",
}


def explain(name: str, error: ValidationError) -> str:
    """pydantic 오류를 사람이 바로 고칠 수 있는 한국어 문장으로 바꾼다."""
    lines = [f"{name}의 모양이 틀렸다."]
    for item in error.errors():
        where = ".".join(str(part) for part in item["loc"]) or "전체"
        kind = item["type"]
        if kind == "literal_error":
            text = f"{item['ctx']['expected']} 중 하나여야 한다"
        elif kind == "value_error":
            text = str(item["ctx"]["error"])
        else:
            text = _MESSAGES.get(kind, item["msg"])
        lines.append(f"- {where}: {text}")
    return "\n".join(lines)
