"""Tests for agent test prompts suite in prompts.py."""

from .conftest import resolved_instruction

from avai.prompts import (
    ALL_TEST_PROMPTS,
    TEST_PROMPTS_BY_AGENT,
    TEST_PROMPTS_NAKKIRAR,
    TEST_PROMPTS_AVVAIYAR,
    TEST_PROMPTS_KAPILAR,
    TEST_PROMPTS_THOLKAPPIYAR,
    TEST_PROMPTS_PARANAR,
    get_test_prompts,
    NAKKIRAR_INSTRUCTION,
    AVVAIYAR_INSTRUCTION,
    KAPILAR_INSTRUCTION,
    THOLKAPPIYAR_INSTRUCTION,
    PARANAR_INSTRUCTION,
)


def test_test_prompts_completeness():
    expected_agents = {"nakkirar", "avvaiyar", "kapilar", "tholkappiyar", "paranar"}
    assert set(TEST_PROMPTS_BY_AGENT.keys()) == expected_agents
    
    assert len(TEST_PROMPTS_NAKKIRAR) > 0
    assert len(TEST_PROMPTS_AVVAIYAR) > 0
    assert len(TEST_PROMPTS_KAPILAR) > 0
    assert len(TEST_PROMPTS_THOLKAPPIYAR) > 0
    assert len(TEST_PROMPTS_PARANAR) > 0
    
    for prompt_obj in ALL_TEST_PROMPTS:
        assert "id" in prompt_obj
        assert "agent" in prompt_obj
        assert "prompt" in prompt_obj
        assert "expected_tools" in prompt_obj
        assert "expected_behavior" in prompt_obj


def test_get_test_prompts_filter():
    nakkirar_prompts = get_test_prompts(agent_name="nakkirar")
    assert len(nakkirar_prompts) == len(TEST_PROMPTS_NAKKIRAR)
    assert all(p["agent"] == "nakkirar" for p in nakkirar_prompts)

    routing_prompts = get_test_prompts(category="routing_image")
    assert len(routing_prompts) > 0
    assert all(p["category"] == "routing_image" for p in routing_prompts)


def test_reexported_instructions():
    assert len(NAKKIRAR_INSTRUCTION) > 0
    assert len(AVVAIYAR_INSTRUCTION) > 0
    assert len(KAPILAR_INSTRUCTION) > 0
    assert len(THOLKAPPIYAR_INSTRUCTION) > 0
    assert len(PARANAR_INSTRUCTION) > 0


PULAVAR_INSTRUCTIONS = {
    "nakkirar": NAKKIRAR_INSTRUCTION,
    "avvaiyar": AVVAIYAR_INSTRUCTION,
    "kapilar": KAPILAR_INSTRUCTION,
    "tholkappiyar": THOLKAPPIYAR_INSTRUCTION,
    "paranar": PARANAR_INSTRUCTION,
}


def _wired_instructions(agent):
    """Every instruction string an agent or its sub-agents actually send.

    Kapilar/paranar/tholkappiyar wrap their persona in a SequentialAgent, so the
    persona text lives on a sub-agent; walking the tree finds it either way.
    """
    found = []
    instruction = resolved_instruction(agent)
    if instruction:
        found.append(instruction)
    for sub in getattr(agent, "sub_agents", None) or []:
        found.extend(_wired_instructions(sub))
    return found


def test_every_registered_pulavar_sends_its_persona_instruction():
    """PULAVAR_INSTRUCTIONS is a hand-maintained copy of the poets registry, so
    a sixth persona would otherwise escape every check below."""
    from avai import poets

    registered = {name.removesuffix("_agent") for name in poets.__all__}
    assert registered == set(PULAVAR_INSTRUCTIONS), (
        "a new persona needs its instruction added to PULAVAR_INSTRUCTIONS"
    )

    for name, instruction in PULAVAR_INSTRUCTIONS.items():
        agent = getattr(poets, f"{name}_agent")
        assert instruction in _wired_instructions(agent), (
            f"{name} does not send the instruction this suite checks"
        )


def test_every_pulavar_persona_carries_the_agreed_rules():
    """The shared rules are a contract, not decoration: every persona that can
    answer a user carries all six. A persona missing one silently answers on a
    looser rule set than its peers."""
    from avai.instructions import (
        ABSTENTION_RULE,
        AGAM_PURAM_RULE,
        CITATION_RULE,
        CONTESTED_INTERPRETATION_RULE,
        PURE_TAMIL_RULE,
        REFLECTION_RULE,
    )

    shared = (
        AGAM_PURAM_RULE,
        CITATION_RULE,
        PURE_TAMIL_RULE,
        ABSTENTION_RULE,
        REFLECTION_RULE,
        CONTESTED_INTERPRETATION_RULE,
    )

    for name, instruction in PULAVAR_INSTRUCTIONS.items():
        for rule in shared:
            assert rule in instruction, f"{name} is missing {rule[:20]!r}"


def test_draft_tamil_rules_pass_the_purity_gate():
    """The rules are the prompt's own model of pure Tamil, so a loan word inside
    one teaches the model to break the gate it is being handed. PURE_TAMIL_RULE
    is excluded because it quotes the substitution examples on purpose."""
    from avai.citation_validator import verify_tamil_purity
    from avai.instructions import (
        ABSTENTION_RULE,
        AGAM_PURAM_RULE,
        CITATION_RULE,
        CONTESTED_INTERPRETATION_RULE,
        REFLECTION_RULE,
    )

    for rule in (
        AGAM_PURAM_RULE,
        CITATION_RULE,
        ABSTENTION_RULE,
        REFLECTION_RULE,
        CONTESTED_INTERPRETATION_RULE,
    ):
        report = verify_tamil_purity(rule)
        assert report.is_pure, [span.term for span in report.spans]


def test_every_pulavar_persona_text_passes_the_purity_gate():
    """The rules above are only half the prompt: each persona's own sentences
    are what the model reads as an example of the register to answer in.

    PURE_TAMIL_RULE quotes the loan words it bans, so it is masked out before
    gating; everything else in a persona must already be pure Tamil."""
    from avai.citation_validator import verify_tamil_purity
    from avai.instructions import PURE_TAMIL_RULE

    for name, instruction in PULAVAR_INSTRUCTIONS.items():
        report = verify_tamil_purity(instruction.replace(PURE_TAMIL_RULE, ""))
        assert report.is_pure, f"{name}: {[span.term for span in report.spans]}"
