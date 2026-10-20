import traceback
from app.agents.patch_generator import generate_patch
from app.tools.patch_validator import validate_patch
from app.tools.diff_generator import generate_unified_diff


async def generate_patch_node(state: dict) -> dict:
    if state.get("status") == "failed":
        return {}

    issue = state.get("issue")
    analysis = state.get("analysis")
    relevant_files = state.get("relevant_files", [])
    repo_path = state.get("repo_path")

    if not issue or not analysis:
        return {
            "status": "failed",
            "errors": ["Issue and analysis are required."],
        }

    if not repo_path:
        return {
            "status": "failed",
            "errors": ["Repository path is missing."],
        }

    if not relevant_files:
        return {
            "status": "failed",
            "errors": [
                "No relevant repository files were found. "
                "A patch cannot be safely generated."
            ],
        }

    repair_context = state.get("repair_context") or {}

    if repair_context:
        repair_instructions = f"""
This is a repair attempt.

Previous test results:
{repair_context.get("test_results", {})}

Reviewer findings:
{repair_context.get("review", {})}

Previous diff:
{repair_context.get("previous_diff", "")}

Fix the identified problems while preserving the
original issue's acceptance criteria.

Do not remove, weaken, or bypass tests merely to
make the test suite pass.

Return a complete, new structured patch proposal.
"""
    else:
        repair_instructions = """
Generate an initial patch proposal for the issue.
Preserve existing behavior except where changes are
required to satisfy the issue.
"""

    try:
        proposal = await generate_patch(
            issue=issue,
            analysis=analysis,
            relevant_files=relevant_files,
            repair_instructions=repair_instructions,
        )

        validation = validate_patch(
            repo_path=repo_path,
            proposal=proposal,
        )

        diff = generate_unified_diff(validation)

        if not diff.strip():
            return {
                "status": "failed",
                "errors": [
                    "The proposed patch contains no changes."
                ],
            }

        return {
            "patch_proposal": validation,
            "patch_validation": validation,
            "patch_diff": diff,
            "diff": diff,
            "status": "patch_proposed",
            "errors": [],
        }

    except Exception as exc:
        traceback.print_exc()

        return {
            "status": "failed",
            "errors": [
                f"Patch generation failed: {type(exc).__name__}: {exc}"
            ],
        }
