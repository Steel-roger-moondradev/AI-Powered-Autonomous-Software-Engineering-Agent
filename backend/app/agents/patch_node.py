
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

    try:
        proposal = await generate_patch(
            issue=issue,
            analysis=analysis,
            relevant_files=relevant_files,
        )

        validation = validate_patch(
            repo_path=repo_path,
            proposal=proposal,
        )

        diff = generate_unified_diff(validation)

        if not diff.strip():
            return {
                "status": "failed",
                "errors": ["The proposed patch contains no changes."],
            }

        return {
            "patch_proposal": validation,
            "patch_validation": validation,
            "patch_diff": diff,
            "status": "patch_proposed",
        }

    except Exception as exc:
        return {
            "status": "failed",
            "errors": [
                f"Patch generation failed: {type(exc).__name__}"
            ],
        }
