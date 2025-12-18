import os
import json
import psycopg2

def lambda_handler(event, context):
    # Check for Cognito authorizer context
    authorizer = (
        event.get("requestContext", {})
        .get("authorizer", {})
    )
    user_id = authorizer.get("claims", {}).get("sub")
    email = authorizer.get("claims", {}).get("email")

    if not user_id or not email:
        return {
            "statusCode": 401,
            "body": json.dumps({"error": "Unauthorized"})
        }

    # DB connection params from env
    db_params = {
        "host": os.environ.get("DB_HOST"),
        "port": os.environ.get("DB_PORT"),
        "dbname": os.environ.get("DB_NAME"),
        "user": os.environ.get("DB_USER"),
        "password": os.environ.get("DB_PASSWORD"),
    }

    plan_tier = None

    try:
        conn = psycopg2.connect(**db_params)
        with conn.cursor() as cur:
            cur.execute(
                "SELECT plan_tier FROM users WHERE id = %s",
                (user_id,)
            )
            row = cur.fetchone()
            if row:
                plan_tier = row[0]
        conn.close()
    except Exception:
        # If DB fails, return minimal profile
        plan_tier = None

    return {
        "statusCode": 200,
        "body": json.dumps({
            "id": user_id,
            "email": email,
            "plan_tier": plan_tier
        })
    }