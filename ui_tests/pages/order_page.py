from playwright.sync_api import Page, Response

from ui_tests.pages.base_page import BasePage


class OrderPage(BasePage):
    def __init__(self, page: Page, base_url: str, order_id: int) -> None:
        super().__init__(page, base_url)
        self.order_id = order_id
        self.cancel_url = self.url(f"/api/orders/{order_id}/cancel")
        self.cancel_button = page.get_by_role("button", name="Cancel order")
        self.status = page.get_by_role("status")
        self.alert = page.get_by_role("alert")

    def open_order(self) -> None:
        self.open(f"/orders/{self.order_id}")

    def cancel(self) -> Response:
        with self.page.expect_response(
            lambda r: r.url == self.cancel_url and r.request.method == "POST"
        ) as pending:
            self.cancel_button.click()
        return pending.value
