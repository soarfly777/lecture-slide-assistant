from lsa.llm import is_retriable


class TransportError(Exception):
    pass


class ReadError(TransportError):
    pass


class WithCode(Exception):
    code = 400


def test_connection_errors_are_retriable():
    assert is_retriable(ReadError("接続が切断された"))
    assert is_retriable(ConnectionAbortedError())
    assert is_retriable(TimeoutError())


def test_wrapped_connection_error_is_retriable():
    try:
        try:
            raise ReadError("inner")
        except ReadError as inner:
            raise RuntimeError("wrapped") from inner
    except RuntimeError as outer:
        assert is_retriable(outer)


def test_other_errors_are_not_retriable():
    assert not is_retriable(ValueError("bad"))
    assert not is_retriable(WithCode())
    