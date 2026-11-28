"""
自定义异常类型。
"""


class ChatError(Exception):
    """问答业务通用异常。"""

    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(message)


class SubjectNotValidError(ChatError):
    """学科不在有效范围内。"""

    def __init__(self, subject: str):
        super().__init__(code=1002, message=f"学科 '{subject}' 不在有效范围内")


class EmptyQuestionError(ChatError):
    """问题内容为空。"""

    def __init__(self):
        super().__init__(code=1003, message="问题内容不能为空")


class RetrieverError(ChatError):
    """RAG 检索异常。"""

    def __init__(self, message: str):
        super().__init__(code=2001, message=message)


class LLMCallError(ChatError):
    """LLM 调用异常。"""

    def __init__(self, message: str):
        super().__init__(code=2002, message=message)