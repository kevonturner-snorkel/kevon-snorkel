from resources import lookup_resources, reload_resources


def test_standards_question_hits_quality_baseline():
    reload_resources()
    answer = lookup_resources("what are T-Bench 3.0 standards", intent="task_quality", min_score=2.0)
    assert answer
    assert "strong" in answer.lower() or "verifier" in answer.lower()


def test_project_question_hits_readme_or_baseline():
    reload_resources()
    answer = lookup_resources("what is terminal bench 3.0", intent="project_question", min_score=2.0)
    assert answer
    assert "bench" in answer.lower()


if __name__ == "__main__":
    test_standards_question_hits_quality_baseline()
    test_project_question_hits_readme_or_baseline()
    print("resources tests passed")
