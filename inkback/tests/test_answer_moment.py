# (2026-12-05) @Jaehyun-Byun 답장 시점의 부모가 아는 것과 모르는 것(그 무렵 뉴스, 흔하던 물건, 아직 없던 말, 아직 만나지 않은 사람)을 바르게 가르는지 확인하는 테스트입니다. 시대 자료(Data_era/)와 데모 가족을 그대로 씁니다.

from datetime import date

import pytest

import answer_moment
import data_shapes
import materials_loader

BORN = date(1997, 9, 9)  # 이순영(p03) 26살의 답장 시점: 지훈이를 낳고 엿새째. 두 달 뒤에 IMF가 온다
WINTER = date(1997, 12, 28)  # 김미정(p02) 23살의 답장 시점: IMF가 터지고 한 달. 태호 씨는 이듬해 4월에 만난다


def persona(**changes) -> data_shapes.Persona:
    data = {"family_id": "p03", "child_name": "지훈", "child_age": 26, "parent_age": 26, "year": 1997, "mode": "기억"}
    return data_shapes.Persona.model_validate({**data, **changes})


def era_term(name: str) -> data_shapes.EraTerm:
    return next(term for term in materials_loader.load_era()[1] if term.term == name)


def test_cutoff_and_when():
    """스냅샷이 있으면 그날, 없으면 그해 전체(마지막 날까지)."""
    assert answer_moment.cutoff(persona(as_of=BORN)) == BORN
    assert answer_moment.when(persona(as_of=BORN)) == "1997년 9월 9일"
    assert answer_moment.cutoff(persona()) == date(1997, 12, 31)
    assert answer_moment.when(persona()) == "1997년"


@pytest.mark.parametrize(
    ("precision", "text"), [("day", "1997년 9월 9일"), ("month", "1997년 9월"), ("season", "1997년 가을"), ("year", "1997년")]
)
def test_date_text_reads_only_what_is_known(precision, text):
    assert answer_moment.date_text(BORN, precision) == text


@pytest.mark.parametrize(
    ("day", "precision", "said"),
    [
        (date(1997, 9, 9), "day", "오늘"),
        (date(1997, 9, 8), "day", "어제"),
        (date(1997, 9, 3), "day", "6일 전"),
        (date(1997, 8, 15), "day", "3주 전"),
        (date(1997, 7, 15), "day", "2개월 전"),
        (date(1997, 9, 1), "month", "이번 달"),
        (date(1997, 9, 7), "season", "요즘"),
        (date(1997, 5, 1), "season", "4개월 전"),
        (date(1996, 4, 14), "day", "작년"),
        (date(1990, 1, 8), "day", "7년 전"),
        (date(1997, 1, 1), "year", "올해"),
        (date(1993, 1, 1), "year", "4년 전"),
        (date(1997, 11, 21), "day", ""),  # 아직 오지 않은 날은 말하지 않는다
    ],
)
def test_ago(day, precision, said):
    assert answer_moment.ago(day, precision, BORN) == said


def test_news_is_the_year_before():
    """그 무렵 뉴스는 답장 시점까지 1년 사이의 일만. 두 달 뒤의 IMF는 9월의 엄마가 모른다."""
    assert [event.id for event in answer_moment.news(BORN)] == ["kia_crisis"]
    assert [event.id for event in answer_moment.news(WINTER)] == [
        "kia_crisis", "pcs_launch", "imf_bailout", "imf_agreement", "election_1997",
    ]  # fmt: skip


def test_things_common_and_rare():
    """1997년 9월: 삐삐와 노래방은 흔하고, 휴대폰과 인터넷은 있지만 드물다. 노래, 아직 없는 것, 사라진 것은 빠진다."""
    common, rare = (set(term.term for term in terms) for terms in answer_moment.things(BORN))
    assert {"삐삐", "CD", "노래방", "PC통신", "수능"} <= common
    assert rare == {"휴대폰", "인터넷", "이메일"}
    assert "카세트테이프" not in common  # 10년보다 오래 흔했던 것은 그날의 모습(스냅샷)에 이미 있다
    assert not {"언젠가는", "IMF", "문자", "학력고사"} & (common | rare)


def test_instead_is_what_existed_then():
    """카카오톡 대신 쓰던 "문자, 삐삐, 전화" 가운데 그날 있던 것만. 문자는 1998년부터, 삐삐는 2001년까지."""
    kakao = era_term("카카오톡")
    assert answer_moment.instead_at(kakao, BORN) == ["삐삐", "전화"]
    assert answer_moment.instead_at(kakao, date(2005, 6, 1)) == ["문자", "전화"]


def test_late_words_group_aliases():
    """같은 말의 여러 이름(카톡, 단톡방)은 한 묶음. 영어는 대소문자를 가리지 않는다."""
    late = answer_moment.late_words("요즘은 카톡 단톡방에서 다 정해. imf 얘기 들었어?", BORN)
    assert [(item.term.term, item.words, item.instead) for item in late] == [
        ("IMF", ["IMF"], []),
        ("카카오톡", ["카톡", "단톡방"], ["삐삐", "전화"]),
    ]
    assert late[1].quoted() == '"카톡", "단톡방"'


def test_late_words_skip_songs_and_plain_words():
    """노래 제목과, 보통 말과 겹치는 이름(era_terms.json의 plain)은 찾지 않는다."""
    text = "언젠가는 너도 알 거야. 스타일 좋은 언니가 도토리묵이랑 멜론을 사 왔어."
    assert answer_moment.late_words(text, date(1990, 1, 1)) == []
    assert [item.term.term for item in answer_moment.late_words("스타크래프트 하러 가자", BORN)] == ["스타크래프트"]
    assert era_term("싸이월드").check_words() == ["싸이월드", "미니홈피", "싸이"]
    assert era_term("언젠가는").check_words() == []


def test_people_not_met_yet():
    """김미정은 1998년 4월에 태호 씨를 만난다. 23살(1997년 12월)에는 모르고, 24살(1998년 11월)에는 안다."""
    family = materials_loader.load_family("p02")
    text = "서연아, 태호 씨가 그러는데 은주도 잘 지낸대."
    assert answer_moment.unknown_names(text, family, WINTER) == ["태호"]
    assert answer_moment.unknown_names(text, family, date(1998, 11, 25)) == []
    assert answer_moment.unknown_names("한태호 씨", family, WINTER) == ["한태호"]  # 한 사람은 한 번만


def test_the_child_is_never_unknown():
    """편지를 쓴 자녀는 아직 태어나기 전이어도 걸리지 않는다 (편지로 알게 된 사람이다)."""
    family = materials_loader.load_family("p02")
    child = next(person for person in family.people if person.name == family.child_name)
    child.names = ["서연"]
    assert answer_moment.unknown_names("서연아, 태호 씨", family, WINTER) == ["태호"]


def test_speech_of_that_time():
    """그 무렵 또래 말: 그날 전 5년 사이에 쓰였다고 확인된 말만. 그날 뒤에 신문에 오른 말과 5년이 지난 말은 빠진다."""
    texts = lambda day: [item.text for item in answer_moment.speech(day)]  # noqa: E731
    assert texts(date(1990, 12, 31)) == []  # 1995년 전 자료는 아직 없다
    nov_1996 = texts(date(1996, 11, 25))
    assert {"방가방가", "머피의 법칙", "^^", "8282", "네티즌"} <= set(nov_1996)
    assert not {"왕따", "정리해고", "캥거루족", "추카"} & set(nov_1996)
    assert {"왕따", "정리해고", "캥거루족", "I am fine"} <= set(texts(date(1998, 12, 31)))
    assert "방가방가" not in texts(date(2001, 6, 1))  # 1995년 12월 자료에서 5년이 지났다
    assert texts(date(2006, 1, 1)) == []


def test_speech_items_name_their_source():
    """또래 말은 모두 출처(자료 이름과 날짜, 주소)를 달고, 날짜를 추정으로 잡았으면 까닭을 적는다."""
    for item in materials_loader.load_era_speech():
        assert item.source and item.url.startswith("https://"), item.text
        assert item.how and item.means, item.text
        if item.kind in ("삐삐 숫자", "이모티콘"):  # 날짜가 없는 회고 자료에서 왔다
            assert item.since_note, item.text
