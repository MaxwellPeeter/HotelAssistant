from src.safety.validator import HookResult


def validate_output_schema(output, task) -> HookResult:
    if not output.reply_text:
        return HookResult(exit_code=2, message="reply_text required")
    if not isinstance(output.commands, list):
        return HookResult(exit_code=2, message="commands must be list")
    return HookResult(exit_code=0)
