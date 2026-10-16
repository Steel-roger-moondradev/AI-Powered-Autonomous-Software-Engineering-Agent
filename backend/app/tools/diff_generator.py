
import difflib


def generate_unified_diff(proposal: dict) -> str:
    output = []

    for change in proposal["changes"]:
        path = change["path"]

        before = change["original_content"] or ""
        after = change["updated_content"]

        before_lines = before.splitlines(keepends=True)
        after_lines = after.splitlines(keepends=True)

        if change["operation"] == "create":
            before_name = "/dev/null"
            after_name = f"b/{path}"
        else:
            before_name = f"a/{path}"
            after_name = f"b/{path}"

        output.extend(
            difflib.unified_diff(
                before_lines,
                after_lines,
                fromfile=before_name,
                tofile=after_name,
                lineterm="\n",
            )
        )

    return "".join(output)
