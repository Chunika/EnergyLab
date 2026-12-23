import os,sys,threading,tempfile
sys.path.insert(0,os.getcwd())
from pathlib import Path
from app import create_server
from playwright.sync_api import sync_playwright
with tempfile.TemporaryDirectory() as folder:
    server=create_server(Path(folder)/"qa.sqlite3",port=0)
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    base=f"http://127.0.0.1:{server.server_port}"
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True,args=["--no-sandbox","--disable-dev-shm-usage"])
        page=browser.new_page(viewport={"width":1440,"height":1080})
        errors=[]
        page.on("pageerror",lambda e: errors.append(str(e)))
        page.goto(base)
        page.locator("#device-rows").get_by_text("Electric heater",exact=True).wait_for()
        assert page.locator("#month-cost").inner_text()=="€43.66",page.locator("#month-cost").inner_text()
        page.screenshot(path=str(Path(folder)/"dashboard-desktop.png"),full_page=True)
        page.get_by_role("button",name="Add appliance").click()
        modal=page.locator("#device-dialog")
        modal.get_by_label("Name",exact=True).fill("QA heater")
        modal.get_by_label("Power (W)").fill("1000")
        modal.get_by_label("Hours per day").fill("2")
        modal.get_by_label("Usage reduction (%)").fill("25")
        modal.get_by_role("button",name="Save appliance").click()
        page.locator("#device-rows").get_by_text("QA heater",exact=True).wait_for()
        assert page.locator("#month-cost").inner_text()=="€58.06",page.locator("#month-cost").inner_text()
        page.get_by_role("button",name="Edit QA heater").click()
        modal.get_by_label("Hours per day").fill("3")
        modal.get_by_role("button",name="Save appliance").click()
        page.wait_for_function("document.querySelector('#month-cost').textContent === '€65.26'")
        page.reload()
        page.locator("#device-rows").get_by_text("QA heater",exact=True).wait_for()
        assert page.locator("#month-cost").inner_text()=="€65.26"
        page.get_by_label("Current €/kWh").fill(".3")
        page.get_by_role("button",name="Update tariffs").click()
        page.wait_for_function("document.querySelector('#hero-note').textContent.includes('€0.30')")
        page.once("dialog",lambda d:d.accept())
        page.get_by_role("button",name="Remove QA heater").click()
        page.locator("#device-rows").get_by_text("QA heater",exact=True).wait_for(state="detached")
        with page.expect_download() as dl:
            page.get_by_role("link",name="Export CSV").click()
        assert dl.value.suggested_filename=="energylab-report.csv"
        page.once("dialog",lambda d:d.accept())
        page.get_by_role("button",name="Reset sample data").click()
        page.wait_for_function("document.querySelector('#month-cost').textContent === '€43.66'")
        page.set_viewport_size({"width":390,"height":844})
        page.screenshot(path=str(Path(folder)/"dashboard-mobile.png"),full_page=True)
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"),"horizontal overflow"
        assert not errors,errors
        print("PASS: real Chromium UI load, add/edit/delete, persistence, tariff change, CSV download, reset, phone layout; no uncaught JS errors.")
        browser.close()
    server.shutdown();server.server_close()
