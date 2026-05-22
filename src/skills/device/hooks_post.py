from src.safety.validator import HookResult


def validate_output_schema(output, task) -> HookResult:
    if not output.reply_text or not isinstance(output.reply_text, str):
        return HookResult(exit_code=2, message="reply_text 缺失或格式错误")
    if not isinstance(output.commands, list):
        return HookResult(exit_code=2, message="commands 必须是列表")
    for cmd in output.commands:
        if "action" not in cmd:
            return HookResult(exit_code=2, message="command 缺少 action 字段")
    return HookResult(exit_code=0)
