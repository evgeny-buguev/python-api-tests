import pytest
from playwright.sync_api import expect

from ui_tests.pages.food_page import FoodPage


@pytest.mark.parametrize("value", ["Pizza", "Soup", "Salad"])
def test_capture_edited_value(page_with_screenshot, value):
    food = FoodPage(page_with_screenshot)
    food.edit_button.click()
    food.first.fill(value)
    expect(food.first).to_have_value(value)
