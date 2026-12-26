from server.observability import execute_sync


def test_tool_execution_has_provenance():

    def sample_operation():
        return {"result": "Test successful"}

    result = execute_sync(
        tool_name="test_tool",
        operation=sample_operation
    )

    assert result["status"] == "success"
    assert result["provenance"]["execution_id"]
    assert result["provenance"]["tool"] == "test_tool"
    assert result["data"]["result"] == "Test successful"