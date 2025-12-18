import os
import json
import psycopg2

def lambda_handler(event, context):
    # Extract user id from Cognito claims
    claims = (
        event.get("requestContext", {})
        .get("authorizer", {})
        .get("claims", {})
    )
    user_id = claims.get("sub")

    # Extract watchlist id from pathParameters
    path_params = event.get("pathParameters") or {}
    watchlist_id = path_params.get("id")

    if not user_id:
        return {
            "statusCode": 401,
            "body": json.dumps({"error": "Unauthorized"})
        }
    if not watchlist_id:
        return {
            "statusCode": 400,
            "body": json.dumps({"error": "Missing watchlist id"})
        }

    db_params = {
        "host": os.environ.get("DB_HOST"),
        "port": os.environ.get("DB_PORT"),
        "dbname": os.environ.get("DB_NAME"),
        "user": os.environ.get("DB_USER"),
        "password": os.environ.get("DB_PASSWORD"),
    }

    deleted = False
    try:
        conn = psycopg2.connect(**db_params)
        with conn.cursor() as cur:
            cur.execute(
                "DELETE FROM watchlists WHERE id = %s AND user_id = %s",
                (watchlist_id, user_id)
            )
            if cur.rowcount > 0:
                deleted = True
        conn.commit()
        conn.close()
    except Exception:
        deleted = False

    if not deleted:
        return {
            "statusCode": 404,
            "body": json.dumps({"error": "Watchlist not found"})
        }

    return {
        "statusCode": 204,
        "body": ""
    }