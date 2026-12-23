"""Monday.com integration for NavDesk AI support tickets."""

import json

from http.client import HTTPException, HTTPSConnection

from src import config

from src.guardrails.output import redact_sensitive_information
from src.mcp_server.ticket_schema import SupportTicket


MONDAY_API_HOST = "api.monday.com"

MONDAY_API_PATH = "/v2"

MONDAY_TIMEOUT_SECONDS = 15


CREATE_TICKET_MUTATION = """
mutation CreateSupportTicket(
    $boardId: ID!,
    $groupId: String!,
    $itemName: String!,
    $columnValues: JSON!
) {
    create_item(
        board_id: $boardId,
        group_id: $groupId,
        item_name: $itemName,
        column_values: $columnValues
    ) {
        id
    }
}
"""


class MondayAPIError(RuntimeError):
    """Raised when Monday.com ticket creation cannot be confirmed."""


def validate_monday_config() -> None:
    """Validate Monday.com credentials and board configuration."""

    if not config.MONDAY_API_TOKEN or not config.MONDAY_API_TOKEN.strip():
        raise RuntimeError("Monday.com API token is missing.")

    if not config.MONDAY_BOARD_ID or not config.MONDAY_BOARD_ID.isdigit():
        raise RuntimeError("Monday.com board ID is invalid.")

    if not config.MONDAY_GROUP_ID or not config.MONDAY_GROUP_ID.strip():
        raise RuntimeError("Monday.com group ID is missing.")

    for field, column_id in config.MONDAY_COLUMN_IDS.items():

        if not column_id or not column_id.strip():
            raise RuntimeError(
                f"Monday.com column ID is missing for {field}."
            )

    column_ids = list(config.MONDAY_COLUMN_IDS.values())

    if len(column_ids) != len(set(column_ids)):
        raise RuntimeError(
            "Monday.com column IDs must be unique."
        )


def build_ticket_payload(
    ticket: SupportTicket,
    employee_id: str,
) -> dict:
    """Prepare validated ticket information for Monday.com."""

    validate_monday_config()

    if employee_id not in config.EMPLOYEE_IDS:
        raise ValueError("Invalid employee identity.")

    columns = config.MONDAY_COLUMN_IDS

    subject = redact_sensitive_information(ticket.subject)

    description = redact_sensitive_information(
        ticket.description
    )

    return {
        "board_id": config.MONDAY_BOARD_ID,
        "group_id": config.MONDAY_GROUP_ID,
        "item_name": subject,
        "column_values": {
            columns["employee_id"]: employee_id,
            columns["category"]: {
                "label": ticket.category,
            },
            columns["priority"]: {
                "label": ticket.priority,
            },
            columns["status"]: {
                "label": "Open",
            },
            columns["description"]: {
                "text": description,
            },
        },
    }


def create_monday_ticket(
    ticket: SupportTicket,
    employee_id: str,
) -> str:
    """Create a Monday.com support ticket and return its item ID."""

    payload = build_ticket_payload(
        ticket=ticket,
        employee_id=employee_id,
    )

    variables = {
        "boardId": payload["board_id"],
        "groupId": payload["group_id"],
        "itemName": payload["item_name"],
        "columnValues": json.dumps(
            payload["column_values"]
        ),
    }

    request_body = {
        "query": CREATE_TICKET_MUTATION,
        "variables": variables,
    }

    headers = {
        "Authorization": config.MONDAY_API_TOKEN,
        "Content-Type": "application/json",
    }

    connection = HTTPSConnection(
        MONDAY_API_HOST,
        timeout=MONDAY_TIMEOUT_SECONDS,
    )

    try:

        connection.request(
            "POST",
            MONDAY_API_PATH,
            body=json.dumps(request_body),
            headers=headers,
        )

        response = connection.getresponse()

        if response.status in (401, 403):
            raise MondayAPIError(
                "Monday.com authentication or permission failed."
            )

        if response.status == 429:
            raise MondayAPIError(
                "Monday.com API rate limit reached."
            )

        if response.status != 200:
            raise MondayAPIError(
                f"Monday.com returned HTTP {response.status}."
            )

        result = json.loads(response.read())

    except TimeoutError as error:

        raise MondayAPIError(
            "Monday.com request timed out. "
            "Ticket creation could not be confirmed."
        ) from error

    except (OSError, HTTPException) as error:

        raise MondayAPIError(
            "Monday.com connection failed. "
            "Ticket creation could not be confirmed."
        ) from error

    except (json.JSONDecodeError, UnicodeDecodeError) as error:

        raise MondayAPIError(
            "Monday.com returned an invalid response."
        ) from error

    finally:

        connection.close()

    if not isinstance(result, dict):
        raise MondayAPIError(
            "Monday.com returned an unexpected response."
        )

    if result.get("errors"):
        raise MondayAPIError(
            "Monday.com reported a ticket creation error."
        )

    data = result.get("data")

    if not isinstance(data, dict):
        raise MondayAPIError(
            "Monday.com response is missing ticket data."
        )

    item = data.get("create_item")

    if not isinstance(item, dict):
        raise MondayAPIError(
            "Monday.com did not return a created ticket."
        )

    ticket_id = item.get("id")

    if not isinstance(ticket_id, str) or not ticket_id.isdigit():
        raise MondayAPIError(
            "Monday.com did not return a valid ticket ID."
        )

    return ticket_id