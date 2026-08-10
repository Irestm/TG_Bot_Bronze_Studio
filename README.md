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
                      MenuGroup, MenuButton, MenuContentItem, ButtonActionType, ContentItemType
  adapters/
    repository.py     Abstract repositories + InMemory and SqlAlchemy implementations
    orm.py             SQLAlchemy Core tables + imperative mapping onto the domain dataclasses
  service_layer/
    unit_of_work.py    AbstractUnitOfWork, InMemoryUnitOfWork, SqlAlchemyUnitOfWork
    use_cases.py        RegisterUser / GetUser / ListUsers (existing "users" module, reused)
    tariff_service.py   tariff catalog + live seat/consultation counters
    order_service.py    create/list/confirm/reject orders, stats
    payment_service.py  PaymentServiceInterface + manual-payment stub (see Payments below)
    menu_service.py      CRUD for the admin-built menu (groups -> buttons -> content), see Menu builder below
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
    keyboards.py              one inline-keyboard builder function per screen
    texts.py                   every user-facing string (HTML formatted) — handlers never hardcode text
    callback_data.py            aiogram CallbackData factories (typed callback_data, no raw strings)
    states/order_states.py       OrderStates
    states/admin_states.py        BroadcastStates, SlotsStates
    states/menu_builder_states.py  MenuBuilderStates, MediaIdStates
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
