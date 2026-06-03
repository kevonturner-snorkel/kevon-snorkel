from dispatcher import dispatch
from thread_context import record_thread_intent, resolve_contextual_followup


def test_submission_recipient_dispatch():
    assert dispatch("who do I send them to").intent == "submission_recipients"


def test_contextual_followup_after_submission_help():
    thread = "ctx-thread-1"
    record_thread_intent(thread, "submission_help")
    response = resolve_contextual_followup(thread, "who do I send them to")
    assert response is not None
    assert "Kevon" in response and "Alejandro" in response


def test_dedupe_repeated_question():
    text = "who do I send them to. who do I send them to"
    assert dispatch(text).intent == "submission_recipients"


if __name__ == "__main__":
    test_submission_recipient_dispatch()
    test_contextual_followup_after_submission_help()
    test_dedupe_repeated_question()
    print("thread_context tests passed")
