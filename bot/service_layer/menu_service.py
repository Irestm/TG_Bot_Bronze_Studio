from __future__ import annotations

from dataclasses import dataclass

from bot.domain.entities import ContentItemType, MenuButton, MenuContentItem, MenuGroup
from bot.service_layer.unit_of_work import UnitOfWorkFactory


@dataclass(frozen=True)
class ContentItemDraft:
    content_type: ContentItemType
    text: str | None = None
    file_id: str | None = None


class MenuService:
    """CRUD for the admin-built menu (groups -> buttons -> content), edited
    entirely from inside the bot. One UoW block per operation, same as every
    other service in this layer."""

    def __init__(self, uow_factory: UnitOfWorkFactory) -> None:
        self._uow_factory = uow_factory

    # -- Groups -----------------------------------------------------------

    async def create_group(self, title: str) -> MenuGroup:
        async with self._uow_factory() as uow:
            existing = await uow.menu_groups.list_all()
            group = MenuGroup(title=title, position=len(existing))
            await uow.menu_groups.add(group)
            await uow.commit()
            return group

    async def list_groups(self) -> list[MenuGroup]:
        async with self._uow_factory() as uow:
            return await uow.menu_groups.list_all()

    async def get_group(self, group_id: int) -> MenuGroup | None:
        async with self._uow_factory() as uow:
            return await uow.menu_groups.get(group_id)

    async def rename_group(self, group_id: int, title: str) -> MenuGroup:
        async with self._uow_factory() as uow:
            group = await uow.menu_groups.get(group_id)
            if group is None:
                raise ValueError(f"Group {group_id} not found")
            group.title = title
            await uow.commit()
            return group

    async def delete_group(self, group_id: int) -> None:
        async with self._uow_factory() as uow:
            buttons = await uow.menu_buttons.list_by_group(group_id)
            for button in buttons:
                await uow.menu_content_items.delete_by_button(button.id)
                await uow.menu_buttons.delete(button.id)
            await uow.menu_groups.delete(group_id)
            await uow.commit()

    # -- Buttons ------------------------------------------------------------

    async def create_button(self, group_id: int, title: str) -> MenuButton:
        async with self._uow_factory() as uow:
            existing = await uow.menu_buttons.list_by_group(group_id)
            button = MenuButton(group_id=group_id, title=title, position=len(existing))
            await uow.menu_buttons.add(button)
            await uow.commit()
            return button

    async def list_buttons(self, group_id: int) -> list[MenuButton]:
        async with self._uow_factory() as uow:
            return await uow.menu_buttons.list_by_group(group_id)

    async def get_button(self, button_id: int) -> MenuButton | None:
        async with self._uow_factory() as uow:
            return await uow.menu_buttons.get(button_id)

    async def rename_button(self, button_id: int, title: str) -> MenuButton:
        async with self._uow_factory() as uow:
            button = await uow.menu_buttons.get(button_id)
            if button is None:
                raise ValueError(f"Button {button_id} not found")
            button.title = title
            await uow.commit()
            return button

    async def delete_button(self, button_id: int) -> None:
        async with self._uow_factory() as uow:
            await uow.menu_content_items.delete_by_button(button_id)
            await uow.menu_buttons.delete(button_id)
            await uow.commit()

    # -- Content --------------------------------------------------------------

    async def set_button_content(self, button_id: int, items: list[ContentItemDraft]) -> list[MenuContentItem]:
        """Replaces all content for a button — editing means resubmitting the
        whole sequence, there's no per-item patch."""
        async with self._uow_factory() as uow:
            await uow.menu_content_items.delete_by_button(button_id)
            saved: list[MenuContentItem] = []
            for position, draft in enumerate(items):
                item = MenuContentItem(
                    button_id=button_id,
                    content_type=draft.content_type,
                    position=position,
                    text=draft.text,
                    file_id=draft.file_id,
                )
                await uow.menu_content_items.add(item)
                saved.append(item)
            await uow.commit()
            return saved

    async def get_button_content(self, button_id: int) -> list[MenuContentItem]:
        async with self._uow_factory() as uow:
            return await uow.menu_content_items.list_by_button(button_id)
