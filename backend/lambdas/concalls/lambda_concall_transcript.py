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

    # Extract concall id from pathParameters
    path_params = event.get("pathParameters") or {}
    concall_id = path_params.get("id")

    if not concall_id:
        return {
            "statusCode": 400,
            "body": json.dumps({"error": "Missing concall id"})
        }

    db_params = {
        "host": os.environ.get("DB_HOST"),
        "port": os.environ.get("DB_PORT"),
        "dbname": os.environ.get("DB_NAME"),
        "user": os.environ.get("DB_USER"),
        "password": os.environ.get("DB_PASSWORD"),
    }

    transcript_data = None
    try:
        conn = psycopg2.connect(**db_params)
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, transcript, transcript_source, updated_at
                FROM concalls
                WHERE id = %s
                """,
                (concall_id,)
            )
            row = cur.fetchone()
            if row:
                columns = [desc[0] for desc in cur.description]
                transcript_data = dict(zip(columns, row))
        conn.close()
    except Exception:
        transcript_data = None

    if not transcript_data:
        return {
            "statusCode": 404,
            "body": json.dumps({"error": "Concall not found"})
        }

    if transcript_data.get("transcript") is None:
        return {
            "statusCode": 404,
            "body": json.dumps({"error": "Transcript not available"})
        }

    return {
        "statusCode": 200,
        "body": json.dumps(transcript_data)
    }