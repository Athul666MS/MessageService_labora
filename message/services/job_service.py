import requests
from django.conf import settings


def check_chat_access(job_id, user_id):
    """
    Ask Job Service whether this user
    can access the chat for this job.
    """

    try:
        response = requests.get(
            f"{settings.JOB_SERVICE_URL}/internal/jobs/{job_id}/chat-access/",
            params={
                "user_id": user_id
            },
            headers={
                "X-Service-Key": settings.SERVICE_API_KEY
            },
            timeout=5
        )

        if response.status_code != 200:
            return False

        data = response.json()

        return data.get("allowed", False)

    except Exception:
        return False