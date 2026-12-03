import pytest

from apply_explanations import apply, apply_option_fixes


def q(qid, stem, opts, ans):
    return {"id": qid, "chapterId": qid // 1000, "questionNo": 1, "question": stem,
            "options": opts, "answer": ans, "explanation": ""}


def test_writes_and_propagates_to_duplicate():
    qs = [q(109001, "CAPM 預期報酬?", ["10%", "11.2%"], 2),
          q(202005, "CAPM 預期報酬？", ["10%", "11.2%"], 2)]
    direct, prop = apply(qs, [{"id": 109001, "answer": 2, "text": "解"}])
    assert (direct, prop) == (1, 1)
    assert qs[1]["explanation"] == "解"


def test_no_propagation_when_correct_option_differs():
    qs = [q(109001, "同題幹", ["A", "B"], 2), q(202005, "同題幹", ["A", "B"], 1)]
    apply(qs, [{"id": 109001, "answer": 2, "text": "解"}])
    assert qs[1]["explanation"] == ""


def test_does_not_overwrite_existing_duplicate_explanation():
    qs = [q(109001, "X", ["A", "B"], 1), q(202005, "X", ["A", "B"], 1)]
    qs[1]["explanation"] = "原有"
    apply(qs, [{"id": 109001, "answer": 1, "text": "新"}])
    assert qs[1]["explanation"] == "原有"


def test_answer_mismatch_raises():
    with pytest.raises(ValueError, match="正解不符"):
        apply([q(105000, "X", ["A", "B"], 2)], [{"id": 105000, "answer": 1, "text": "解"}])


def test_unknown_id_raises():
    with pytest.raises(ValueError, match="沒有 id"):
        apply([q(105000, "X", ["A", "B"], 2)], [{"id": 1, "answer": 1, "text": "解"}])


def test_option_fix_is_idempotent_and_guarded():
    qs = [q(202018, "X", ["0.04", "0.02"], 2)]
    fx = [{"id": 202018, "from": ["0.04", "0.02"], "to": ["4%", "2%"]}]
    assert apply_option_fixes(qs, fx) == 1
    assert apply_option_fixes(qs, fx) == 0
    assert qs[0]["options"] == ["4%", "2%"]
    qs[0]["options"] = ["別的"]
    with pytest.raises(ValueError, match="人工確認"):
        apply_option_fixes(qs, fx)
