# Terminal Bench 3.0 Strong Task Baseline

This file is a generic baseline for advising ECs on high-quality Terminal Bench 3.0 tasks. It is derived from internal task evaluation patterns, but it must not expose or recreate any specific task idea.

## Strong TB3 Task Characteristics

A strong Terminal Bench 3.0 task should be:

1. Realistic
- Represents work a skilled engineer or domain expert could realistically be paid to do.
- Belongs to an economically valuable software, infrastructure, data, ML, systems, or tooling domain.
- Avoids toy problems, artificial puzzles, and superficial API fixes.

2. Outcome-verifiable
- The verifier checks externally observable behavior, not implementation style.
- Passing requires solving the actual task, not matching a hardcoded path.
- Tests cover both normal behavior and edge cases.
- The oracle solution reliably gets reward 1.0.
- The nop agent should fail.

3. Well-specified
- The instruction clearly states the expected outcome.
- Required files, paths, outputs, and formats are explicit.
- The task gives enough information to solve the problem, but does not give away the solution.
- Ambiguity is avoided unless ambiguity is intrinsic to the real-world task and handled by the verifier.

4. Meaningfully difficult
- Difficulty should come from deep reasoning, debugging, integration, or domain complexity.
- Difficulty should not come from missing information, arbitrary scale, hidden requirements, flaky tests, broken setup, or disabled network access.
- Strong difficulty often involves multiple interacting subsystems or constraints.
- The task should target a low pass rate for current frontier models, per current project guidance.

5. Robust
- Tests are deterministic and not flaky.
- The environment is reproducible.
- Timeouts are appropriate.
- Dependencies are pinned where appropriate.
- The task remains valid over time.

6. Semantically deep
- The verifier should catch semantic failures, not just structural ones.
- Strong tasks often test invariants, recovery behavior, consistency, correctness over repeated operations, or cross-component behavior.
- Good tests distinguish “looks valid” from “actually correct.”

7. Iterative and diagnosable
- Failures should point to meaningful areas of the task.
- Milestones should map to coherent subsystems or behaviors.
- Reviewers should be able to understand what each test proves.

## Common Weak Patterns

Avoid tasks that are:
- Simple bug fixes with one obvious patch.
- Pure formatting or lint cleanup.
- Trivial CRUD/API behavior.
- Artificially hard because of huge files or slow builds.
- Dependent on hidden knowledge not in the repo or prompt.
- Mostly about installing dependencies.
- Broken by platform/environment issues rather than task difficulty.
- Verifiable only through brittle exact strings.
- Too close to a known public issue, tutorial, benchmark, or online solution.

## Good Verifier Design

A strong verifier should:
- Test all behavior promised in instruction.md.
- Include edge cases and negative cases.
- Check durable outputs, state transitions, invariants, or end-to-end behavior.
- Avoid overfitting to the oracle implementation.
- Avoid tests that agents can pass by hardcoding.
- Use deterministic seeds and stable data when randomness is involved.
- Fail clearly when the task is semantically incomplete.

## Good Milestone Design

For milestone tasks:
- Each milestone should represent a meaningful capability or subsystem.
- Milestones should build toward an end-to-end invariant.
- Each milestone should have clear verification commands.
- Later milestones should test integration across earlier fixes.
- Do not create milestones that are just arbitrary slices of the same simple bug.

## Bot Guidance

When an EC asks whether an idea is good:
- Give directional feedback only.
- Do not approve the task.
- Ask whether the idea is realistic, outcome-verifiable, well-specified, meaningfully difficult, robust, and semantically deep.
- Recommend sending the task idea and completed rubrics to Kevon and Alejandro for approval before full development.

When an EC asks for a better task idea:
- Do not provide a complete task idea.
- Offer generic patterns and qualities.
- Encourage the EC to use their own domain expertise.
- Suggest categories of complexity, such as persistence, recovery, multi-service behavior, data consistency, compiler/runtime behavior, distributed systems, ML infrastructure, databases, developer tools, or non-Python systems.
- Avoid recreating any private example.

When an EC asks for troubleshooting help:
- Ask one focused diagnostic question at a time.
- First separate task correctness from environment/tooling/model issues.
- For Harbor/agent issues, first check oracle, nop, Docker health, credentials, and direct model run.
- Escalate only after collecting the key diagnostic results.
