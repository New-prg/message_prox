# message-prox

`message-prox` is an application that connects to your messengers and email, collects incoming messages, sorts them by importance using an LLM, and builds a response schedule based on your availability in Google Calendar.

## Project idea

Checking your phone every 3 minutes out of habit is just as bad as constantly paying attention to notifications from important and unimportant chats full of unimportant information.

To break the habit of wasting time on pointless chat and email checks, you need to structure how you work with them. That is exactly why `message-prox` is being built.

## How it should work

1. The application connects to your communication channels: messengers and email.
2. It fetches new messages and converts them into a unified format.
3. The LLM evaluates importance, urgency, context, and the expected action.
4. Based on data from Google Calendar, the system determines when you actually have time and attention available for replies.
5. As a result, it builds a queue and a schedule for processing messages.
6. Highly urgent messages go straight to notifications and bypass the calendar.

## Integrations with messengers and other message sources

The repository currently contains the first basic step toward such integrations: a simple Telegram CLI client written in Python.

### Telegram CLI

The current implementation can:

- log in as a regular Telegram user
- persist a local Telethon session
- print unread messages with full text
- avoid sending explicit read acknowledgements through the API
- store the session by default in a stable path: `~/.local/state/message-prox/user.session`

### Telegram integration setup

You need `api_id` and `api_hash` from `https://my.telegram.org`.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
export TG_API_ID=123456
export TG_API_HASH=your_api_hash
```

Optionally, you can override the session file path:

```bash
export TG_SESSION_PATH=.telegram/user
```

If `TG_SESSION_PATH` is not set, `~/.local/state/message-prox/user` is used.

### Using the Telegram CLI

Authorization:

```bash
message-prox login
```

Viewing unread messages:

```bash
message-prox unread
```

Limit the number of chats and messages per chat:

```bash
message-prox unread --limit-dialogs 10 --limit-messages 20
```

### Current Telegram integration limitations

The CLI does not call `send_read_acknowledge` and does not send a separate command to mark messages as read. At the same time, the actual behavior still depends on Telegram server-side logic and on other Telegram clients, so this solution is built around the principle of “do not explicitly acknowledge reads from the CLI side.”

The `unread` command tries to show actual incoming unread messages: it uses the server-side `read_inbox_max_id` boundary, excludes outgoing messages from the user, and limits history scanning so it does not fall through into the full chat log.

## Further development

The next logical steps for the project are:

- add email integrations
- connect Google Calendar
- introduce a unified internal message format across different sources
- add LLM-based importance and urgency classification
- learn to build a proper reply queue and response schedule
