import pytest

from twenty import accounts, practice, rules

def test_guesses_are_normalised():
    assert rules.is_correct("elephant", "an Elephant!")
    assert rules.is_correct("bicycle", "the bike")
    assert not rules.is_correct("elephant", "elephant seal")

def test_practice_host_answers_from_facts():
    assert rules.practice_answer("elephant", "Does it have a trunk?") == "yes"
    assert rules.practice_answer("elephant", "Is it a fruit?") == "no"

def test_practice_reply_shapes():
    assert '"answer"' in practice.reply("The secret is moon.\nanswer", "Is it in space?")
    assert '"hint"' in practice.reply("The secret is moon.\nWrite a one sentence hint", "Give the hint.")

def test_line_length():
    with pytest.raises(rules.BadMove):
        rules.clean_line("a")
    with pytest.raises(rules.BadMove):
        rules.clean_line("a" * 201)
    assert rules.clean_line("  is   it big? ") == "is it big?"

def test_score():
    assert rules.score("won", 1, False) > rules.score("won", 10, False) > rules.score("won", 10, True)
    assert rules.score("lost", 20, False) == 0
    assert rules.score("won", 20, True) >= rules.MIN_WIN

def test_fallback_hint_never_names_secret():
    for secret in rules.SECRETS:
        assert not rules.mentions_secret(secret["id"], rules.fallback_hint(secret["id"]))

def test_passwords():
    stored = accounts.hash_password("hunter22a")
    assert accounts.verify_password("hunter22a", stored)
    assert not accounts.verify_password("hunter22b", stored)
    assert not accounts.verify_password("x", "garbage")
    with pytest.raises(accounts.AccountError):
        accounts.check_password("short1")
    with pytest.raises(accounts.AccountError):
        accounts.check_password("lettersonly")

def test_names_and_tags():
    assert accounts.check_username("Kid_Genius9") == "Kid_Genius9"
    for bad in ("ab", "has space", "x" * 21, "émile"):
        with pytest.raises(accounts.AccountError):
            accounts.check_username(bad)
    tags = {accounts.new_game_tag() for _ in range(500)}
    assert len(tags) == 500
    assert all(tag.startswith("TQ-") and len(tag) == 9 for tag in tags)

def test_limiter():
    limiter = accounts.Limiter(2, 60)
    assert limiter.allow("a") and limiter.allow("A")
    assert not limiter.allow("a")
    assert limiter.allow("b")

def test_recovery_codes():
    code = accounts.new_recovery_code()
    assert len(code) == 19 and code.count("-") == 3
    stored = accounts.recovery_hash(code)
    assert accounts.recovery_matches(code, stored)
    assert accounts.recovery_matches(code.lower().replace("-", " "), stored)
    assert not accounts.recovery_matches(accounts.new_recovery_code(), stored)
    assert not accounts.recovery_matches(code, None)
