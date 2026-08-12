# Backend Python Developer + AI — sales bot

Telegram bot that sells the "Backend Python Developer + AI интенсив" course:
tariff cards, an order FSM, manual-payment confirmation, and an admin panel.
Built on the cosmicpython-style skeleton (Repository, Unit of Work, use
cases/services) — see https://www.cosmicpython.com/book/preface.html.

## Layers

```
bot/
  domain/            entities — plain Python, no framework/DB/Telegram imports
                      User, Order, Tariff, OrderStatus, TariffSlot, SlotType,
                      MenuGroup, MenuButton, MenuContentItem, ButtonActionType, ContentItemType,
                      PasswordVault, PasswordEntry (see Password manager below)
  adapters/
    repository.py     Abstract repositories + InMemory and SqlAlchemy implementations
    orm.py             SQLAlchemy Core tables + imperative mapping onto the domain dataclasses
    nabve_client.py     HTTP adapter to a personal NABVE1 assistant instance (see NABVE below)
  service_layer/
    unit_of_work.py    AbstractUnitOfWork, InMemoryUnitOfWork, SqlAlchemyUnitOfWork
    use_cases.py        RegisterUser / GetUser / ListUsers (existing "users" module, reused)
    tariff_service.py   tariff catalog + live seat/consultation counters
    order_service.py    create/list/confirm/reject orders, stats
    payment_service.py  PaymentServiceInterface + manual-payment stub (see Payments below)
    menu_service.py      CRUD for the admin-built menu (groups -> buttons -> content), see Menu builder below
    transcription_service.py  faster-whisper wrapper for voice messages, see Voice messages below
    summarization_service.py   rut5_base_sum_gazeta wrapper, see Voice messages below
    password_manager_service.py Argon2 + Fernet vault/entries, see Password manager below
  entrypoints/telegram/
    handlers.py         /start, /help, main menu, "about" (existing "core" router, extended)
    tariffs.py           tariff list + Base/Pro/Max cards
    individual.py         individual-lesson card
    faq.py                 FAQ list/answers
    contact.py              "write to us": relays a user's message to all admins (reply flow lives in admin.py)
    order.py                 order FSM shared by every tariff
    admin.py                  /admin: stats, order list, broadcast, Max-seat management
    admin_tools.py             admin-only: reply with the file_id of any sticker/photo/video sent
    menu_builder.py             admin-only: in-bot constructor for menu_groups/buttons/content
    custom_menu.py               public: renders the groups/buttons the admin built
    nabve.py                      admin-only: "🤖 NABVE" — status/free-text command bridge/plugin
                                   approval for a personal NABVE1 assistant instance, see NABVE below
    password_manager.py            /passwords — every user's own encrypted vault, see Password manager below
    keyboards.py              one inline-keyboard builder function per screen
    texts.py                   every user-facing string (HTML formatted) — handlers never hardcode text
    callback_data.py            aiogram CallbackData factories (typed callback_data, no raw strings)
    states/order_states.py       OrderStates
    states/admin_states.py        BroadcastStates, SlotsStates
    states/menu_builder_states.py  MenuBuilderStates, MediaIdStates
    states/nabve_states.py         AskNabveStates
    states/password_manager_states.py PasswordManagerStates
    render.py                      edit-in-place helper (handles the photo-message edge case)
  bootstrap.py         wires the SQLAlchemy engine/session + all services (the one place that
                        knows about concrete implementations)
  config.py             environment-based settings (token, admin ids, DB, manager username)
main.py                 process entrypoint: builds the bot, registers every router, starts polling
migrations/              Alembic migrations (async), schema mirrors bot/adapters/orm.py
tests/                   service-layer tests against the in-memory UoW — no Telegram, no DB
```

The rule that keeps this useful: only `entrypoints/`, `bootstrap.py` and
`adapters/` are allowed to import a concrete implementation (SQLAlchemy,
aiogram). `service_layer/` and `domain/` only depend on the abstractions in
`adapters/repository.py` and `service_layer/unit_of_work.py`.

## Setup

### 1. Postgres via Docker

```bash
copy .env.example .env      # fill in BOT_TOKEN, ADMIN_IDS
docker compose up -d db
```

### 2. Apply migrations

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
alembic upgrade head
```

### 3. Run the bot

Either locally:

```bash
python main.py
```

...or fully in Docker (bot + db together):

```bash
docker compose up -d
docker compose run --rm bot alembic upgrade head   # first time only
```

### BotFather

In @BotFather, run `/setcommands` for your bot and set:

```
start - Начать / главное меню
admin - Админ-панель (только для админов)
```

(`main.py` also calls `bot.set_my_commands(...)` on startup, so this is
belt-and-suspenders — useful mainly so the commands show up before the bot's
first run.)

## Tests

```bash
pytest
```

Tests run against `in_memory_uow_factory()` — no Postgres needed. The
Postgres-backed path (`SqlAlchemyUnitOfWork`) is exercised by actually running
the bot against `docker compose up db`.

## Payments (current state)

There's no real payment gateway yet. `PaymentService.create_payment_stub()`
marks the order `PENDING_MANUAL_PAYMENT` and the customer is told a manager
will send payment details personally. An admin then taps "✅ Подтвердить
оплату" on the order notification, which calls
`OrderService.confirm_payment()` — that button stands in for a payment
webhook. See the `# TODO` in `bot/service_layer/payment_service.py` for where
a real gateway (ЮKassa / Stripe / crypto) plugs in: only `PaymentService`
changes, `PaymentServiceInterface` and every caller stay the same.

## Voice messages (transcription + "📝 Кратко" summarization)

Any voice message sent to the bot (or a reply to one, tagging the bot in a
group) gets transcribed via `TranscriptionService` (faster-whisper, `ru`
forced, CPU int8). The transcript reply carries a "📝 Кратко" button, which
sends it through `SummarizationService` — a small Russian abstractive
summarization model, [`rut5_base_sum_gazeta`](https://huggingface.co/IlyaGusev/rut5_base_sum_gazeta).

That model's own input window is small (~550-600 tokens), so a long
transcript is summarized in map-reduce fashion: split into chunks small
enough to fit, each chunk summarized independently, then the combined
chunk-summaries are summarized again — recursively, until the result is
short enough to be the final answer.

**Fixed:** the chunk-splitting only ever split on sentence-ending
punctuation (`.`/`!`/`?`). Real speech transcribed by Whisper often has long
stretches with few or no such marks — someone talking without a clear pause
reads as one giant "sentence" to that splitter. That single oversized piece
then went to the model as one chunk, and the model call's own
`truncation=True` (a necessary safety net against feeding it more than its
window can hold) silently cut it down to the token budget — meaning
whatever came after roughly the first ~550 tokens of an unpunctuated
transcript was **discarded before the model ever saw it**, not summarized.
The visible symptom was a "summary" that read like the message had simply
been cut off partway through, because for a long enough voice message, that
is literally what was happening.

The fix (`SummarizationService._split_oversized_sentence`) additionally
splits any single sentence-shaped piece that's still over the token budget
on its own, on whitespace, so every chunk handed to the model is guaranteed
to fit — the map-reduce pass now actually covers the whole transcript
regardless of how (or whether) it's punctuated. See
`tests/test_summarization_service.py` for the regression coverage (an
unpunctuated, artificially long transcript that must come out split into
multiple in-budget chunks, and a marker placed near the end of one that must
survive into the summarization input).

## Menu builder (admin panel → 🧩 Конструктор меню)

Lets any admin in `ADMIN_IDS` add/edit/delete custom buttons appended to the
main menu — no code changes, no deploy. Structure: **groups** (top-level
entries shown in the main menu) contain **buttons**, each with **content**
(an ordered sequence of text/photo/video/sticker messages, replayed to the
user when they tap it — text items are HTML, so links work).

- Create/rename/delete a group: 🧩 Конструктор меню → ➕/✏️/🗑.
- Add a button: open a group → ➕ Добавить кнопку → type its label → send
  the content as one or more messages (mix text, photo, video, sticker) →
  ✅ Готово. ❌ Отмена during content collection deletes the just-created
  (still-empty) button; canceling an *edit* leaves the old content untouched.
- Edit an existing button: open it → 🖊 Изменить содержимое — this replaces
  the whole content sequence, there's no per-item patch.
- 🆔 Узнать ID (next to the constructor in the admin menu): send a sticker,
  photo, or video and the bot replies with its `file_id` — handy for
  building content without digging through logs.

Only one button action exists today (`ButtonActionType.TEXT` — show the
composed content); `bot/domain/entities.py` documents where to add a new
action type without touching `MenuButton` itself.

## NABVE (admin panel → 🤖 NABVE)

Optional remote-control bridge to a personal NABVE1 voice-assistant instance
running on a home PC, over [Tailscale](https://tailscale.com/) (a private
mesh VPN — this bot usually runs on a VPS, which can't otherwise reach a
LAN-only home machine).
Set `NABVE_BASE_URL` (the assistant machine's tailscale IP, e.g.
`http://100.x.x.x:8756` — get it with `tailscale ip -4` on that machine) and
`NABVE_API_TOKEN` (NABVE1's `data/api_token.txt`) in `.env`; the "🤖 NABVE"
button simply doesn't appear in the admin menu when either is unset (see
`bot/config.py::Settings.nabve_configured`).

- 📡 Статус — NABVE1's current voice-loop state.
- 💬 Написать команду — free text goes through NABVE1's own
  interpret → AI-router → dispatch pipeline (the same one its desktop app
  uses), including composite multi-step commands. A response requiring
  confirmation (a `dangerous=True` command, e.g. "выключи компьютер") shows
  Да/Отмена buttons instead of running immediately.
- 🧩 Ожидающие плагины — NABVE1's `plugin_agent` module generates small
  plugins from repeated voice questions it doesn't have a command for;
  candidates awaiting review show up here with their generated code, to
  approve or reject without being at the PC. A push notification for a new
  candidate arrives automatically if NABVE1's own
  `TELEGRAM_NOTIFY_BOT_TOKEN`/`TELEGRAM_NOTIFY_CHAT_ID` are set to this same
  bot's token and your Telegram id.

All calls go through `bot/adapters/nabve_client.py::NabveClient` — the only
place that knows NABVE1's HTTP API shape (see that repo's `core/main.py`).
Same `X-Assistant-Token` header NABVE1's own desktop frontend sends; no
per-route scoping on that side, so this client doesn't need one either.

## Password manager (`/passwords`)

Every user of the bot (not just admins) gets their own encrypted password
vault. First use of `/passwords` (or the "🔐 Менеджер паролей" button on the
main menu) asks them to pick a master password; every use after that asks
for it again — there's no "stay unlocked" between sessions, and the master
password itself is never stored.

**Adding an entry** asks for a title, then for a throwaway word (e.g.
«собака») — but that word is discarded, never used to derive anything. The
actual saved password is generated by `secrets` (a real CSPRNG): 20
characters, guaranteed at least one uppercase/lowercase/digit/symbol. The
reasoning is worth stating plainly, because the original spec described it
the other way round ("the word turns into the password"): a KDF over a
guessable dictionary word is not actually strong, salted or not — a salt
isn't secret, so anyone who knows or guesses the word can reproduce the
same derivation in one attempt. True randomness is the only way to make a
generated password both strong *and* different every time, which is what
was actually wanted.

**Cryptography** (`bot/service_layer/password_manager_service.py`):
- Master password verification: `argon2-cffi`'s `PasswordHasher` —
  `PasswordVault.master_password_hash` is the encoded Argon2 string only,
  never the password itself.
- Entry encryption: a *second*, independently-salted raw Argon2id KDF call
  (`argon2.low_level.hash_secret_raw`, `PasswordVault.key_salt`) derives a
  32-byte key from the same master password, used as a `cryptography.fernet.Fernet`
  key to encrypt each `PasswordEntry.encrypted_password`. Two different
  salts for the same master password (verification hash vs. encryption
  key) keep the two cryptographically independent.
- The derived Fernet key exists only in `FSMContext` memory for the
  duration of one unlocked session (`aiogram`'s `MemoryStorage`, same as
  every other transient flow in this bot) — never written to the database,
  never logged. It's dropped the moment the user leaves back to the main
  menu, and the message containing the typed master password is deleted
  from the chat right after it's read.
- `PasswordManagerService.get_entry`/`update_entry` check
  `entry.telegram_id` against the requesting user before returning/mutating
  anything, so a guessed or brute-forced `entry_id` from someone else's
  vault can't be read or overwritten — it looks identical to "not found."

See `tests/test_password_manager_service.py` for the regression coverage
(wrong-password rejection, cross-user isolation, decrypt round-trip,
same trigger word producing different passwords for different users).

## Adding a new feature

1. Add/extend an entity in `bot/domain/entities.py` if needed.
2. Add repository methods on the relevant `AbstractXRepository` and implement
   them on both the in-memory and SQLAlchemy adapters (`bot/adapters/repository.py`),
   mapping any new table in `bot/adapters/orm.py` + an Alembic migration.
3. Add the business logic as a method on an existing service, or a new
   `bot/service_layer/x_service.py` if it's a new domain concept — one UoW
   block per operation, same as the existing services.
4. Wire it in `bot/bootstrap.py`.
5. Add texts to `texts.py`, a keyboard builder to `keyboards.py`, callback
   data to `callback_data.py`, states to `states/` if it's a multi-step flow.
6. Add a thin handler in an existing router (if it belongs there) or a new
   `bot/entrypoints/telegram/x.py` with its own `Router` + `register_handlers`,
   then wire it in `main.py` the same way the others are wired.
7. Test the service directly in `tests/` against `in_memory_uow_factory()`.
