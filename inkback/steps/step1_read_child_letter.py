# (2026-11-29) @Jaehyun-Byun 1단계 자녀 편지 읽기: 들어온 편지를 글자로 옮깁니다. 글 편지는 그대로 옮기고, 손글씨 사진 편지는 Claude가 읽어 옮깁니다.

"""
1. 자녀 편지 읽기

하는 일: 들어온 편지를 글자로 옮긴다
도구:    글 편지는 그대로 옮기고, 사진 편지는 Claude 비전으로 읽는다
받는 것: 실행 폴더의 letter_in.txt 또는 fax_in.* (둘 다 있으면 letter_in.txt)
만드는 것: 실행 폴더의 letter.json

사진 편지를 읽는 순서
  1. 사진을 연다. 휴대폰 사진은 찍은 방향대로 바로 세운다 (사진에 든 회전 정보)
  2. Claude가 한 번에 보는 크기(긴 변 2576픽셀, 375만 화소)보다 크면 줄인다. 팩스 PDF는 그대로 보낸다
  3. 사진과 읽기 규칙(READ_RULES)을 Claude에게 보낸다
  4. Claude는 쓴 그대로 옮긴 글(text)과 읽기 어려웠던 곳(unclear)을 정해 둔 모양(Reading)으로 돌려준다
  5. letter.json에 method "ocr"로 남긴다
"""

import base64
import io
from pathlib import Path

from PIL import Image, ImageOps, ImageSequence, UnidentifiedImageError
from pydantic import Field

import claude_api
import config
import data_shapes
import run_folder

STEP = 1
NAME = "자녀 편지 읽기"
DOES = "들어온 편지를 글자로 옮긴다"
TOOL = "글 편지는 그대로, 사진 편지는 Claude 비전"
INPUTS = ("letter_in.txt|fax_in.*",)
OUTPUT = "letter.json"
PHASE = 4  # 사진 편지 읽기 (개발 4단계를 앞당겨 2026-12-04에 만들었다)

MAX_EDGE = 2576  # Claude가 사진을 보는 최대 크기: 긴 변 2576픽셀
MAX_PIXELS = 3_750_000  # 그리고 375만 화소. 더 크면 어차피 서버가 줄이므로 미리 줄여 보낸다
READ_EFFORT = "medium"  # 사진 읽기의 생각 깊이 (모델 기본값). 흘려 쓴 글씨를 자주 틀리면 high로 올린다

# 결과 예시 (studio의 "예시로 채우기", 가짜 모드에서 사진을 읽은 셈 치는 답). Sample_input_letters/s05_사진.jpg를 읽은 모양이다
EXAMPLE = {
    "text": (
        "엄마에게,\n\n"
        "엄마, 나 요즘 취업 때문에 잠이 안 와.\n"
        "원서를 몇 번이나 떨어졌는지 몰라.\n"
        "친구들은 다 붙는 것 같은데 나만 제자리야.\n"
        "엄마도 스물다섯 살 때 이랬어?\n\n"
        "2026년 11월, 민지가"
    ),
    "method": "ocr",
    "unclear": [],
}

READ_RULES = """\
너는 손으로 쓴 한국어 편지를 글자로 옮겨 적는 사람이다. 사진 속 편지를 쓴 사람이 쓴 그대로 옮긴다.

옮기는 규칙
1. 보이는 글자만 옮긴다. 맞춤법, 띄어쓰기, 말투, 문장 부호를 고치지 않는다. 틀린 글자도 틀린 그대로 둔다.
2. 줄은 편지의 줄 그대로 나누고, 빈 줄로 띄운 곳은 빈 줄로 둔다.
3. 줄을 그어 지운 글자는 옮기지 않는다. 줄 사이에 끼워 쓴 글자는 들어갈 자리에 넣는다.
4. 그림, 낙서, 편지지 무늬, 인쇄된 글자(편지지 상표, 팩스 머리글)는 옮기지 않는다.
5. 읽기 어려운 글자는 앞뒤 문맥으로 가장 그럴듯한 글자를 쓰고, 그 자리를 unclear에 적는다.
   예: "3번째 줄 '잠이': '감이'일 수도 있다"
6. 끝내 읽을 수 없는 글자는 한 글자마다 [?]로 쓰고, 그 자리를 unclear에 적는다.
7. 편지에 없는 말을 보태거나 빼지 않는다. 요약하거나 설명하지 않는다.
8. 사진에 편지가 없거나 글을 하나도 읽을 수 없으면 text를 비운다.
"""

ASK = "자녀가 부모에게 쓴 손글씨 편지다. 사진이 여러 장이면 순서대로 이어서, 규칙대로 옮겨 적는다."


class Reading(data_shapes.Shape):
    """사진을 읽은 Claude가 돌려주는 모양. 이 모양을 벗어난 답은 API가 막는다."""

    text: str = Field(description="편지 글 전체. 쓴 그대로, 줄바꿈 유지. 편지가 없으면 빈 글자")
    unclear: list[str] = Field(description="읽기 어려웠던 곳. 없으면 빈 목록")


def run(run_dir: Path) -> Path:
    """INPUTS를 읽어 OUTPUT을 만들고 그 경로를 돌려준다."""
    typed = run_dir / "letter_in.txt"
    if typed.exists():
        text = typed.read_text(encoding="utf-8").strip()
        if not text:
            raise ValueError("letter_in.txt가 비어 있다")
        return run_folder.write(run_dir, OUTPUT, {"text": text, "method": "typed"})
    reading = read_photo(run_folder.find(run_dir, "fax_in.*"))
    letter = data_shapes.Letter(text=reading.text, method="ocr", unclear=reading.unclear)
    return run_folder.write(run_dir, OUTPUT, letter)


def read_photo(path: Path) -> Reading:
    """사진 편지를 Claude에게 보여 주고, 쓴 그대로 옮긴 글과 읽기 어려웠던 곳을 받는다."""
    reading = claude_api.parse(
        model=config.GENERATE_MODEL,
        system=READ_RULES,
        user=[*photo_blocks(path), {"type": "text", "text": ASK}],
        output_format=Reading,
        example={"text": EXAMPLE["text"], "unclear": EXAMPLE["unclear"]},
        effort=READ_EFFORT,
    )
    text = reading.text.strip()
    if not text:
        raise ValueError(f"{path.name}에서 편지 글을 찾지 못했다 (빈 종이, 너무 흐린 사진, 편지가 아닌 사진)")
    return Reading(text=text, unclear=reading.unclear)


def photo_blocks(path: Path) -> list[dict]:
    """편지 파일을 Claude에게 보낼 내용 묶음으로 바꾼다. PDF는 그대로, 사진은 장마다 바로 세우고 줄여서."""
    if path.suffix.lower() == ".pdf":
        return [_block("document", "application/pdf", path.read_bytes())]
    try:
        with Image.open(path) as image:
            # 여러 장짜리 TIFF 팩스는 장마다 사진 하나
            return [_block("image", "image/jpeg", _jpeg(page)) for page in ImageSequence.Iterator(image)]
    except UnidentifiedImageError:
        raise ValueError(f"{path.name}을(를) 사진으로 열지 못했다 (파일이 깨졌거나 사진이 아니다)") from None


def _jpeg(page: Image.Image) -> bytes:
    """바로 세우고, 투명한 곳은 흰 종이로 채우고, 최대 크기 안으로 줄여 JPEG로 바꾼다."""
    page = ImageOps.exif_transpose(page)
    if page.mode in ("1", "L"):
        page = page.convert("L")  # 흑백 팩스는 흑백 그대로
    else:
        rgba = page.convert("RGBA")
        page = Image.alpha_composite(Image.new("RGBA", rgba.size, "white"), rgba).convert("RGB")
    scale = min(1.0, MAX_EDGE / max(page.size), (MAX_PIXELS / (page.width * page.height)) ** 0.5)
    if scale < 1:
        page = page.resize((int(page.width * scale), int(page.height * scale)), Image.Resampling.LANCZOS)
    buffer = io.BytesIO()
    page.save(buffer, format="JPEG", quality=90)
    return buffer.getvalue()


def _block(kind: str, media_type: str, data: bytes) -> dict:
    """Claude에게 보낼 사진(image)이나 문서(document) 묶음 하나."""
    encoded = base64.standard_b64encode(data).decode("ascii")
    return {"type": kind, "source": {"type": "base64", "media_type": media_type, "data": encoded}}
