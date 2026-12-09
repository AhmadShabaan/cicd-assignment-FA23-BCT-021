import os
import time

import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

BASE_URL = os.getenv("BASE_URL", "http://app:5000")


@pytest.fixture
def browser():
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    driver = webdriver.Remote(
        command_executor=os.getenv("SELENIUM_URL", "http://selenium:4444/wd/hub"),
        options=options,
    )
    yield driver
    driver.quit()


def test_add_task_and_persist_after_reload(browser):
    title = f"Automated task {time.time_ns()}"
    browser.get(BASE_URL)
    browser.find_element(By.ID, "title").send_keys(title)
    browser.find_element(By.CSS_SELECTOR, "button[type='submit']").click()
    WebDriverWait(browser, 10).until(
        EC.visibility_of_element_located((By.XPATH, f"//li[contains(., '{title}')]"))
    )
    browser.refresh()
    assert title in browser.find_element(By.ID, "task-list").text


def test_delete_task(browser):
    title = f"Task to delete {time.time_ns()}"
    browser.get(BASE_URL)
    browser.find_element(By.ID, "title").send_keys(title)
    browser.find_element(By.CSS_SELECTOR, "button[type='submit']").click()
    task = WebDriverWait(browser, 10).until(
        EC.visibility_of_element_located((By.XPATH, f"//li[contains(., '{title}')]"))
    )
    task.find_element(By.CSS_SELECTOR, "button").click()
    WebDriverWait(browser, 10).until(
        EC.invisibility_of_element_located((By.XPATH, f"//li[contains(., '{title}')]"))
    )
    assert title not in browser.find_element(By.ID, "task-list").text
