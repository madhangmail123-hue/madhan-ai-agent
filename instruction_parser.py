import re


def parse_instruction(instruction: str) -> dict:
    if not isinstance(instruction, str) or not instruction.strip():
        raise ValueError("Please provide a non-empty instruction.")

    text = re.sub(r"\s+", " ", instruction.strip().lower())

    form_keywords = ("form", "fill", "enter", "details", "fields")

    if not any(word in text for word in form_keywords):
        raise ValueError(
            "Unsupported instruction. Try asking to fill a form."
        )

    no_submit_phrases = (
        "do not submit",
        "don't submit",
        "dont submit",
        "without submitting",
        "not submit",
        "never submit",
    )

    submission_requested = (
        "submit" in text
        and not any(phrase in text for phrase in no_submit_phrases)
    )

    plan = [
        {
            "action": "open_url",
            "description": "Open the approved practice form URL",
        },
        {
            "action": "fill_form",
            "description": "Fill the supported form fields",
        },
        {
            "action": "verify_fields",
            "description": "Read back and verify the field values",
        },
    ]

    if submission_requested:
        plan.append({
            "action": "request_submission_approval",
            "description": (
                "Ask the user for approval; do not submit automatically"
            ),
        })

    return {
        "original_instruction": instruction,
        "plan": plan,
        "submission_requested": submission_requested,
        "browser_execution_performed": False,
    }


if __name__ == "__main__":
    print("Madhan AI Agent - Instruction Parser")
    user_instruction = input("Enter your instruction: ")

    try:
        result = parse_instruction(user_instruction)

        print("\nGenerated plan:")
        for index, step in enumerate(result["plan"], start=1):
            print(
                f'{index}. {step["action"]}: '
                f'{step["description"]}'
            )

        print(
            "\nSubmission requested:",
            result["submission_requested"],
        )
        print(
            "Browser execution performed:",
            result["browser_execution_performed"],
        )

    except ValueError as error:
        print("\nInstruction error:", error)