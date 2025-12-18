import os
import json
import psycopg2

def lambda_handler(event, context):
    # Extract company id from pathParameters
    path_params = event.get("pathParameters") or {}
    company_id = path_params.get("id")

    if not company_id:
        return {
            "statusCode": 400,
            "body": json.dumps({"error": "Missing company id"})
        }

    db_params = {
        "host": os.environ.get("DB_HOST"),
        "port": os.environ.get("DB_PORT"),
        "dbname": os.environ.get("DB_NAME"),
        "user": os.environ.get("DB_USER"),
        "password": os.environ.get("DB_PASSWORD"),
    }

    analysis = None
    try:
        conn = psycopg2.connect(**db_params)
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT *
                FROM files
                WHERE company_id = %s AND type = 'ANALYSIS'
                ORDER BY created_at DESC
                LIMIT 1
                """,
                (company_id,)
            )
            row = cur.fetchone()
            if row:
                columns = [desc[0] for desc in cur.description]
                analysis = dict(zip(columns, row))
        conn.close()
    except Exception:
        analysis = None

    if not analysis:
        return {
            "statusCode": 404,
            "body": json.dumps({"error": "Analysis not found"})
        }

    return {
        "statusCode": 200,
        "body": json.dumps(analysis)
    }