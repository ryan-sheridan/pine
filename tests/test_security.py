from pine.security import (
    email_problem,
    hash_password,
    password_problem,
    verify_password,
)


def test_hash_round_trip():
    stored = hash_password("correct horse battery")
    assert stored != "correct horse battery"
    assert verify_password("correct horse battery", stored)
    assert not verify_password("wrong password", stored)


def test_hash_is_salted():
    assert hash_password("same password") != hash_password("same password")


def test_verify_rejects_garbage():
    assert not verify_password("anything", "not-a-hash")


def test_student_email_only():
    assert email_problem("x21384612@student.ncirl.ie") is None
    assert email_problem("X21384612@Student.NCIRL.IE") is None
    assert email_problem("student@gmail.com") is not None
    assert email_problem("x21384612@ncirl.ie") is not None


def test_password_length():
    assert password_problem("12345678") is None
    assert password_problem("short") is not None
