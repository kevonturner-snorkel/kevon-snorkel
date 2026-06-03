from support_engine import THREAD_STATES, handle_support, handle_taskgroup


def test_taskgroup_flow():
    thread_ts = "test-thread"
    THREAD_STATES.pop(thread_ts, None)

    msg1 = """
    Hello bot I keep getting error

    Error: unhandled errors in a TaskGroup (1 sub-exception)

    stb harbor run -p tasks/amazing-sunshine -a terminus -m @anthropic/claude-opus-4-6
    """

    response1 = handle_taskgroup(thread_ts, msg1)

    assert response1 is not None
    assert "oracle" in response1
    assert "nop" in response1
    assert "Source:" not in response1
    assert "harbor check" not in response1
    assert "stb keys refresh" not in response1

    msg2 = """
    oracle: Working perfectly (reward = 1.0).

    nop: Ran fine.

    terminus: Failing instantly with an unhandled TaskGroup error.

    Docker server is on 29.4.3 with no active containers.
    """

    response2 = handle_taskgroup(thread_ts, msg2)

    assert response2 is not None
    assert "stb keys refresh" in response2
    assert "stb harbor run -m @anthropic/claude-opus-4-6 -p tasks/amazing-sunshine" in response2
    assert "Source:" not in response2


def test_api_error_flow():
    thread_ts = "api-thread"
    THREAD_STATES.pop(thread_ts, None)

    msg1 = (
        "my runs keep failing exiting with API error "
        "stb harbor run -p tasks/foo -a terminus -m @anthropic/claude-opus-4-6"
    )
    response1 = handle_support(thread_ts, msg1, intent="api_error")

    assert response1 is not None
    assert "stb keys refresh" in response1
    assert "stb keys show" in response1
    assert "Source:" not in response1

    response2 = handle_support(thread_ts, "What stb command should I run?")

    assert response2 is not None
    assert "stb keys refresh" in response2
    assert "stb keys show" in response2
    assert "tasks/foo" in response2
    assert "Source:" not in response2


if __name__ == "__main__":
    test_taskgroup_flow()
    test_api_error_flow()
    print("support_engine tests passed")
