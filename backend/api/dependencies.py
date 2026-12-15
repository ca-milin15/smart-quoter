from backend.api.lambda_client import OrchestratorLambdaClient


def get_workflow_client() -> OrchestratorLambdaClient:
    return OrchestratorLambdaClient()
