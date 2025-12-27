import dotenv
import os

import slack_sdk.errors
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler


dotenv.load_dotenv()
app = App(token=os.environ["SLACK_BOT_TOKEN"])
client = app.client
ADMIN_USER_ID = os.environ["ADMIN_USER_ID"]
PERSONAL_CHANNEL_ID = os.environ["PERSONAL_CHANNEL_ID"]


get_conversation_channel_id = lambda user_id: client.conversations_open(users=user_id)["channel"]["id"]


@app.command("/punch-the-drywall")
def request_to_join(ack, respond, command):
    ack()
    respond(blocks=[
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"You requested to join <@{ADMIN_USER_ID}>'s personal channel. Please fill out the form below."
            }
        },
        {
            "type": "input",
            "element": {
                "type": "plain_text_input",
                "multiline": True,
                "action_id": "why_field"
            },
            "label": {
                "type": "plain_text",
                "text": "Why do you want to join?",
                "emoji": True
            },
            "optional": False
        },
        {
            "type": "actions",
            "elements": [
                {
                    "type": "button",
                    "text": {
                        "type": "plain_text",
                        "text": "Submit Request",
                        "emoji": True
                    },
                    "value": command["user_id"],
                    "action_id": "submit_request"
                }
            ]
        }
    ])


@app.action("submit_request")
def send_request_for_approval(ack, body, respond):
    ack()
    state_values = body["state"]["values"]
    why_field_value = list(state_values.values())[0]["why_field"]["value"]
    user_id = body["user"]["id"]
    respond("Your request to join has been recieved. You'll get a DM when it gets reviewed!")
    client.chat_postMessage(channel=ADMIN_USER_ID, blocks=[
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"<@{user_id}> wants to join <#{PERSONAL_CHANNEL_ID}>:"
            }
        },
		{
			"type": "section",
			"text": {
				"type": "mrkdwn",
				"text": why_field_value
			}
		},
        {
            "type": "actions",
            "elements": [
                {
                    "type": "button",
                    "text": {
                        "type": "plain_text",
                        "emoji": True,
                        "text": "Approve"
                    },
                    "style": "primary",
                    "value": user_id,
                    "action_id": "approve"
                },
                {
                    "type": "button",
                    "text": {
                        "type": "plain_text",
                        "emoji": True,
                        "text": "Deny"
                    },
                    "style": "danger",
                    "value": user_id,
                    "action_id": "deny"
                }
            ]
        }
    ], text=f"<@{user_id}> wants to join <#{PERSONAL_CHANNEL_ID}>")


@app.action("approve")
def approve(ack, body):
    ack()
    user_id_to_add = body["actions"][0]["value"]
    admin_conversation_channel_id = get_conversation_channel_id(ADMIN_USER_ID)
    client.chat_update(channel=admin_conversation_channel_id, ts=body["container"]["message_ts"], text=f"<@{user_id_to_add}>'s request to join <#{PERSONAL_CHANNEL_ID}> was *approved*.")
    try:
        client.conversations_invite(channel=PERSONAL_CHANNEL_ID, users=user_id_to_add)
        client.chat_postMessage(channel=user_id_to_add, text=f"Your request to join my personal channel was approved! Feel free to yap around here, or share things you think I'll find cool, but try to keep the topic vaguely related to me.\n\n- <@{ADMIN_USER_ID}>")
    except slack_sdk.errors.SlackApiError:
        pass


@app.action("deny")
def deny(ack, body):
    ack()
    user_id_to_deny = body["actions"][0]["value"]
    admin_conversation_channel_id = get_conversation_channel_id(ADMIN_USER_ID)
    client.chat_update(channel=admin_conversation_channel_id, ts=body["container"]["message_ts"], text=f"<@{user_id_to_deny}>'s request to join <#{PERSONAL_CHANNEL_ID}> was *denied*.")
    client.chat_postMessage(channel=user_id_to_deny, text=f"Your request to join my personal channel was denied. Don't take it personally, I probably just don't know you yet. Feel free to try again in a bit :)\n\n- <@{ADMIN_USER_ID}>")


if __name__ == "__main__":
    SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"]).start()