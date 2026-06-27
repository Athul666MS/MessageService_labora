# Message Service

Message Service provides job-based chat rooms, REST chat history, and WebSocket message delivery for accepted Labora jobs. It uses Django Channels with Redis and stores all delivered chat messages in MySQL.

## Responsibilities

- Create one chat room per accepted job.
- Serve chat history for authenticated job participants/admins.
- Authenticate WebSocket connections with an Auth Service JWT passed as a query parameter.
- Validate that WebSocket sender and receiver belong to the chat room.
- Persist messages and notify recipients.

## Features

- REST chat history by `job_id`.
- WebSocket endpoint for real-time job chat.
- Redis-backed channel layer.
- Service-key protected chat-room creation used by Application Service.
- `new_message` notification after message persistence.

## API Endpoints

Base path: `/api/`

| Method | Path | Auth | Description |
| --- | --- | --- | --- |
| `GET` | `chat/history/?job_id=<id>` | Client, freelancer, or admin JWT | Return messages for the authenticated user and job. |

## Internal Service Endpoints

`internal/chatrooms/create/` validates `X-Service-Key` manually against `SERVICE_API_KEY`.

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `internal/chatrooms/create/` | Create or return a chat room for `job_id`, `client_id`, and `freelancer_id`. |

## WebSocket API

| Path | Auth | Description |
| --- | --- | --- |
| `ws/chat/<job_id>/?token=<JWT>` | Query-string JWT | Connect to a job chat room. |

Client message payload:

```json
{
  "receiver_id": 12,
  "content": "Hello"
}
```

Broadcast payload includes `id`, `job_id`, `sender_id`, `receiver_id`, `content`, and `created_at`.

## Authentication

REST APIs use `message.authentication.CustomJWTAuthentication`. WebSockets decode the `token` query parameter with the RS256 public key and set `scope["user_id"]` and `scope["role"]`. Connections without a valid user id are closed.

## Environment Variables

| Variable | Purpose |
| --- | --- |
| `DJANGO_SECRET_KEY` | Django secret key. |
| `DEBUG` | Enables debug mode when set to `True`. |
| `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` | MySQL database configuration. |
| `JWT_PUBLIC_KEY_PATH` | Public key used for REST and WebSocket JWT verification. |
| `SERVICE_API_KEY` | Shared key for internal chat-room creation. |
| `REDIS_HOST`, `REDIS_PORT` | Redis connection used by Channels. Defaults to `127.0.0.1:6379`. |
| `NOTIFICATION_SERVICE_URL` | Used by shared notification client. |
| `*_SERVICE_URL` | Additional service URL settings loaded by settings. |

## Setup

```bash
cd MessageService
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
daphne project.asgi:application -p 8004
```

Redis must be running for WebSocket delivery.

## Service Architecture

- Django project: `project`
- App: `message`
- REST views: `message/views.py`
- WebSocket consumer: `message/consumers.py`
- WebSocket auth middleware: `message/middleware.py`
- Channel routing: `message/routing.py`
- Outbound dependency: Notification Service through shared notification client

## Database Models

- `ChatRoom`: stores unique `job_id`, `client_id`, `freelancer_id`, and creation timestamp.
- `Message`: stores sender, receiver, job id, content, read/deleted flags, and creation timestamp with indexes for chat access patterns.

## Notification/Event Flow

When a WebSocket message is saved, the service sends `new_message` to the receiver after the database transaction commits.
