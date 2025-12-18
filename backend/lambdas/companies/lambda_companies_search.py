import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../..")))
from backend.lib.cognito_auth import authenticate_request

import json
import psycopg2
from opensearchpy import OpenSearch, RequestsHttpConnection
from requests_aws4auth import AWS4Auth
import boto3

REGION = os.environ["OPENSEARCH_REGION"]
HOST = os.environ["OPENSEARCH_HOST"]
SERVICE = "es"
INDEX_NAME = "companies"

credentials = boto3.Session().get_credentials()
auth = AWS4Auth(
    credentials.access_key,
    credentials.secret_key,
    REGION,
    SERVICE,
    session_token=credentials.token,
)

os_client = OpenSearch(
    hosts=[{"host": HOST, "port": 443}],
    http_auth=auth,
    use_ssl=True,
    verify_certs=True,
    connection_class=RequestsHttpConnection,
)

def lambda_handler(event, context):
    # --- Cognito JWT authentication ---
    headers = event.get("headers", {}) or {}
    auth_header = headers.get("Authorization") or headers.get("authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        return {
            "statusCode": 401,
            "body": json.dumps({
                "error_code": "UNAUTHENTICATED",
                "message": "Invalid or missing JWT token"
            })
        }
    token = auth_header.split(" ", 1)[1]
    try:
        authenticate_request(token)
    except Exception:
        return {
            "statusCode": 401,
            "body": json.dumps({
                "error_code": "UNAUTHENTICATED",
                "message": "Invalid or missing JWT token"
            })
        }
    # --- End authentication ---

    # Extract query parameter 'q'
    params = event.get("queryStringParameters") or {}
    q = params.get("q") if params else None

    if not q or not q.strip():
        return {
            "statusCode": 400,
            "body": json.dumps({"error": "Missing or empty 'q' parameter"})
        }

    query = {
        "size": 10,
        "query": {
            "multi_match": {
                "query": q,
                "fields": [
                    "display_name^3",
                    "ticker^2",
                    "isin"
                ],
                "type": "bool_prefix"
            }
        }
    }

    response = os_client.search(index=INDEX_NAME, body=query)

    items = []
    for hit in response["hits"]["hits"]:
        src = hit["_source"]
        items.append({
            "id": src["id"],
            "isin": src["isin"],
            "display_name": src["display_name"],
            "ticker": src["ticker"],
            "exchange": src["exchange"],
            "sector_name": src["sector_name"],
        })

    return {
        "statusCode": 200,
        "body": json.dumps({
            "items": items,
            "total_count": response["hits"]["total"]["value"],
            "search_term": q
        })
    }