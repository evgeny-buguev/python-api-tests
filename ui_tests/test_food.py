import pytest
from playwright.sync_api import expect

from ui_tests.pages.food_page import FoodPage


@pytest.fixture
def food(opened_page):
    return FoodPage(opened_page)


def test_edit_preserves_initial_value(food):
    expect(food.fields).to_have_count(1)
    expect(food.first).to_have_value("Pizza")
    expect(food.first).to_be_disabled()
    expect(food.edit_button).to_be_visible()

    food.edit_button.click()
    expect(food.first).to_be_editable()
    expect(food.first).to_have_value("Pizza")
    food.first.fill("Soup")
    expect(food.first).to_have_value("Soup")
    food.first.fill("Salad")
    expect(food.first).to_have_value("Salad")


@pytest.mark.parametrize("value", ["Soup", "Pasta", "Salad", "Овощной суп"])
def test_save_preserves_value_and_locks_field(food, value):
    food.save_first(value)
    expect(food.first).to_have_value(value)
    expect(food.first).to_be_disabled()


def test_edit_again_after_save(food):
    food.save_first("Soup")
    expect(food.first).to_have_value("Soup")
    expect(food.first).to_be_disabled()
    food.save_first("Pasta")
    expect(food.first).to_have_value("Pasta")
    expect(food.first).to_be_disabled()


def test_new_row_is_independent_of_first(food):
    expect(food.fields).to_have_count(1)
    food.add_row()
    food.second.fill("Salad")
    expect(food.second).to_have_value("Salad")
    expect(food.first).to_have_value("Pizza")


def test_save_new_row_preserves_previous_edit(food):
    food.save_first("Soup")
    expect(food.first).to_be_disabled()
    food.add_row()
    food.second.fill("Salad")
    food.save_button.click()
    expect(food.second).to_have_value("Salad")
    expect(food.second).to_be_disabled(timeout=10_000)
    expect(food.first).to_be_disabled()
    expect(food.first).to_have_value("Soup")
