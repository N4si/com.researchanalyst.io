import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../..")))
from backend.lib.cognito_auth import authenticate_request

import json
import psycopg2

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

    # Extract isin from pathParameters
    path_params = event.get("pathParameters") or {}
    isin = path_params.get("isin")

    if not isin:
        return {
            "statusCode": 400,
            "body": json.dumps({"error": "Missing isin"})
        }

    db_params = {
        "host": os.environ.get("DB_HOST"),
        "port": os.environ.get("DB_PORT"),
        "dbname": os.environ.get("DB_NAME"),
        "user": os.environ.get("DB_USER"),
        "password": os.environ.get("DB_PASSWORD"),
    }

    company = None
    try:
        conn = psycopg2.connect(**db_params)
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM companies WHERE isin = %s",
                (isin,)
            )
            row = cur.fetchone()
            if row:
                columns = [desc[0] for desc in cur.description]
                company = dict(zip(columns, row))
        conn.close()
    except Exception:
        company = None

    if not company:
        return {
            "statusCode": 404,
            "body": json.dumps({"error": "Company not found"})
        }

    return {
        "statusCode": 200,
        "body": json.dumps(company, default=str)
    }