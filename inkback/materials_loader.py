# (2026-12-04) @Jaehyun-Byun 사람이 쓰고 고치는 재료(Data_families(demo)/의 가족, Sample_input_letters/의 시험 편지)를 읽어 정해 둔 모양으로 돌려주는 파일입니다.

"""
재료 읽기

Data_families(demo)/<id>_<이름>/     profile.json, voice.json, memories.json  ->  data_shapes.Family
Data_families(real)/<id>_<이름>/      진짜 가족. 모양은 같고 Git에 올라가지 않는다
Sample_input_letters/<id>_<제목>.txt   머리말(family, age, avoid), --- 줄, 본문  ->  data_shapes.LetterFile
                                     같은 이름의 사진(<id>_<제목>.jpg 등)을 두면 손글씨 사진 편지가 되고, 본문은 사진 속 글의 정답이 된다

family_label()  화면과 터미널에 보일 가족 이름 한 줄
start_run()     시험 편지 한 통으로 새 실행 폴더를 만든다 (simulate, studio가 쓴다)
"""

import json
from pathlib import Path

from pydantic import ValidationError

import config
import run_folder
import data_shapes

FAMILY_DIRS = (config.DEMO_FAMILIES_DIR, config.REAL_FAMILIES_DIR)
LETTER_KEYS = ("family", "age", "avoid")


def family_folders() -> dict[str, Path]:
    """가족 id와 폴더를 짝지어 돌려준다. 폴더 이름 "p01_박선영"에서 "_" 앞이 id다."""
    found: dict[str, Path] = {}
    for base in FAMILY_DIRS:
        if not base.is_dir():
            continue
        for folder in sorted(base.iterdir()):
            if not (folder / "profile.json").is_file():
                continue
            family_id = folder.name.split("_", 1)[0]
            if family_id in found:
                raise ValueError(f"가족 id {family_id}가 두 폴더에 있다: {found[family_id].name}, {folder.name}")
            found[family_id] = folder
    return found


def list_families() -> list[str]:
    """가족 id 목록."""
    return list(family_folders())


def load_family(family_id: str) -> data_shapes.Family:
    """가족 폴더의 세 파일을 합치고 모양을 확인해 돌려준다."""
    folders = family_folders()
    if family_id not in folders:
        have = ", ".join(folders) or "없음"
        raise FileNotFoundError(f"가족 {family_id}이(가) 없다 (있는 가족: {have})")
    folder = folders[family_id]
    profile = _read_json(folder / "profile.json")
    if profile.get("family_id", family_id) != family_id:
        raise ValueError(f"{folder.name}/profile.json의 family_id가 폴더 이름과 다르다")
    memories = folder / "memories.json"
    data = {
        **profile,
        "family_id": family_id,
        "voice": _read_json(folder / "voice.json"),
        "memories": _read_json(memories) if memories.exists() else [],
    }
    try:
        return data_shapes.Family.model_validate(data)
    except ValidationError as error:
        raise ValueError(data_shapes.explain(f"Data_families(demo)/{folder.name}", error)) from None


def family_label(family_id: str) -> str:
    """"p01 박선영(엄마), 민지". 가족을 읽지 못하면 그렇다고 붙인다."""
    try:
        family = load_family(family_id)
    except (OSError, ValueError):
        return f"{family_id} (읽기 오류)"
    return f"{family_id} {family.parent_name}({family.relation}), {family.child_name}"


def list_letters() -> list[Path]:
    """Sample_input_letters/ 안의 시험 편지 파일(.txt) 목록."""
    if not config.SAMPLE_LETTERS_DIR.is_dir():
        return []
    return sorted(config.SAMPLE_LETTERS_DIR.glob("*.txt"))


def find_letter(key: str) -> Path:
    """파일 경로나 편지 id("s01")로 시험 편지 파일을 찾는다. 사진 경로를 주면 같은 이름의 머리말 파일(.txt)을 찾는다."""
    path = Path(key)
    if path.is_file():
        if path.suffix.lower() == ".txt":
            return path
        header = path.with_suffix(".txt")
        if not header.is_file():
            raise FileNotFoundError(f"{path.name}의 머리말 파일 {header.name}이(가) 없다 (family, age를 적어 같은 이름으로 만든다)")
        return header
    matches = [path for path in list_letters() if path.stem.split("_", 1)[0] == key]
    if not matches:
        have = ", ".join(path.stem for path in list_letters()) or "없음"
        raise FileNotFoundError(f"시험 편지 {key}이(가) 없다 (있는 편지: {have})")
    return matches[0]


def load_letter(path: Path) -> data_shapes.LetterFile:
    """머리말과 본문을 읽는다. 같은 이름의 사진(s05_사진.jpg 등)이 있으면 함께 묶는다."""
    lines = path.read_text(encoding="utf-8").splitlines()
    if "---" not in lines:
        raise ValueError(f"{path.name}: 머리말과 본문 사이에 --- 줄이 없다")
    cut = lines.index("---")

    header: dict[str, str] = {}
    for line in lines[:cut]:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, colon, value = line.partition(":")
        key = key.strip()
        if not colon or key not in LETTER_KEYS:
            raise ValueError(f"{path.name}: 머리말 줄 {line!r}을(를) 읽지 못했다 (쓸 수 있는 칸: {', '.join(LETTER_KEYS)})")
        header[key] = value.strip()

    letter_id, _, title = path.stem.partition("_")
    photo = next((path.with_suffix(s) for s in data_shapes.FAX_SUFFIXES if path.with_suffix(s).exists()), None)
    data = {
        "letter_id": letter_id,
        "title": title,
        "family_id": header.get("family", ""),
        "child_age": header.get("age"),
        "avoid": [word.strip() for word in header.get("avoid", "").split(",") if word.strip()],
        "text": "\n".join(lines[cut + 1 :]).strip(),
        "photo": photo,
    }
    try:
        return data_shapes.LetterFile.model_validate(data)
    except ValidationError as error:
        raise ValueError(data_shapes.explain(path.name, error)) from None


def start_run(
    letter: data_shapes.LetterFile,
    *,
    child_age: int | None = None,
    settings: data_shapes.Settings | None = None,
    photo: bool = False,
    source: str = "sim",
) -> Path:
    """시험 편지로 새 실행 폴더를 만든다. 자녀 나이는 바꿔 볼 수 있고, photo=True면 글 대신 사진을 넣는다.
    편지의 avoid(답장에 나오면 안 되는 말)는 주문서에 옮겨 자동 점검이 쓴다."""
    request = data_shapes.Request(
        family_id=letter.family_id,
        child_age=child_age or letter.child_age,
        source=source,
        letter_id=letter.letter_id,
        avoid=letter.avoid,
        settings=settings or data_shapes.Settings(),
    )
    family = load_family(letter.family_id)
    if photo or not letter.text:
        if letter.photo is None:
            raise ValueError(f"{letter.letter_id}에는 사진이 없다")
        return run_folder.create(request, family, fax=(letter.photo.name, letter.photo.read_bytes()))
    return run_folder.create(request, family, letter_text=letter.text)


def _read_json(path: Path):
    if not path.exists():
        raise FileNotFoundError(f"{path.parent.name}/{path.name}이(가) 없다")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"{path.parent.name}/{path.name}의 JSON 형식이 틀렸다 ({error.lineno}번째 줄): {error.msg}") from None
