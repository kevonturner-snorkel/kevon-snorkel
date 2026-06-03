from dispatcher import dispatch


def check(text, expected):
    result = dispatch(text)
    assert result.intent == expected, f"{text!r} -> {result.intent}, expected {expected}"


def test_mention_ids_with_underscores_are_stripped():
    from support_engine import clean_mention_text

    assert clean_mention_text("<@U_BOT> hello") == "hello"


def test_dispatcher_intents():
    check("Error: unhandled errors in a TaskGroup (1 sub-exception)", "taskgroup")
    check(
        "buggy version is now consistently passing as well, threshold not reliably differentiating baseline from fix",
        "validation_gap",
    )
    check(
        "execution times are very small, speedup 1.07x, compiler may optimize loop, volatile",
        "tiny_timing",
    )
    check("Can you review my ZIP and validation notes?", "zip_review")
    check("I have a task idea, can I start building?", "task_idea_approval")
    check("what makes a strong TB3 task?", "task_quality")
    check("what are T-Bench 3.0 standards", "task_quality")
    check("what is terminal bench 3.0?", "project_question")
    check("what is tbench 3.0", "project_question")
    check("who do I send them to", "submission_recipients")
    check("who is kevon", "team_contacts")
    check("what are next steps after a task is submitted", "submission_aftercare")
    check("explain task.toml verifier timeout", "project_question")
    check("i need a cake recipe", "out_of_scope")
    check("my runs keep failing exiting with API error", "api_error")
    check("what command should I run?", "stb_command_help")
    assert dispatch("validation notes only").intent != "zip_review"


if __name__ == "__main__":
    test_mention_ids_with_underscores_are_stripped()
    test_dispatcher_intents()
    print("dispatcher tests passed")
