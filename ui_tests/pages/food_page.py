from playwright.sync_api import Page, expect


class FoodPage:
    def __init__(self, page: Page) -> None:
        self.fields = page.get_by_role("textbox")
        self.first = self.fields.first
        self.second = self.fields.nth(1)
        self.edit_button = page.get_by_role("button", name="Edit", exact=True)
        self.save_button = page.get_by_role("button", name="Save", exact=True)
        self.add_button = page.get_by_role("button", name="Add", exact=True)

    def save_first(self, text: str) -> None:
        self.edit_button.click()
        self.first.fill(text)
        self.save_button.click()

    def add_row(self) -> None:
        self.add_button.click()
        expect(self.fields).to_have_count(2, timeout=10_000)
