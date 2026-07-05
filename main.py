from fastapi import FastAPI, HTTPException
import re

app = FastAPI()

assets = [
    {"id": 1, "serial_number": "SN-MAC-01", "model": "MacBook Pro M3", "stock_available": 5, "status": "READY"},
    {"id": 2, "serial_number": "SN-DELL-02", "model": "Dell UltraSharp 27", "stock_available": 10, "status": "READY"},
    {"id": 3, "serial_number": "SN-THINK-03", "model": "ThinkPad X1 Carbon", "stock_available": 0, "status": "REPAIRING"}
]

allocations = [
    {
        "id": 1,
        "asset_id": 1,
        "employee_email": "dev.nguyen@company.com",
        "allocated_quantity": 1,
        "start_date": "2026-07-01",
        "duration_months": 12
    }
]

STATUS = ["READY", "ALLOCATED", "REPAIRING", "SCRAPPED"]

EMAIL_REGEX = r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$'


# ====================== ASSETS ======================

@app.post("/assets")
def create_asset(asset: dict):

    for a in assets:
        if a["serial_number"].lower() == asset["serial_number"].lower():
            raise HTTPException(400, "Serial number already exists")

    if len(asset["model"].strip()) < 2 or len(asset["model"]) > 255:
        raise HTTPException(400, "Model must be between 2 and 255 characters")

    if asset["stock_available"] < 0:
        raise HTTPException(400, "Stock must be greater than or equal to 0")

    if asset["status"] not in STATUS:
        raise HTTPException(400, "Invalid status")

    new_asset = asset.copy()
    new_asset["id"] = len(assets) + 1

    assets.append(new_asset)

    return new_asset


@app.get("/assets")
def get_assets(
        keyword: str = None,
        status: str = None,
        min_stock: int = None):

    result = assets

    if keyword:
        keyword = keyword.lower()
        result = [
            a for a in result
            if keyword in a["serial_number"].lower()
            or keyword in a["model"].lower()
        ]

    if status:
        result = [a for a in result if a["status"] == status]

    if min_stock is not None:
        result = [
            a for a in result
            if a["stock_available"] >= min_stock
        ]

    return result


@app.get("/assets/{asset_id}")
def get_asset(asset_id: int):

    for a in assets:
        if a["id"] == asset_id:
            return a

    raise HTTPException(404, "Asset not found")


@app.put("/assets/{asset_id}")
def update_asset(asset_id: int, asset: dict):

    for a in assets:
        if a["id"] != asset_id and a["serial_number"].lower() == asset["serial_number"].lower():
            raise HTTPException(400, "Serial number already exists")

    if len(asset["model"].strip()) < 2 or len(asset["model"]) > 255:
        raise HTTPException(400, "Model must be between 2 and 255 characters")

    if asset["stock_available"] < 0:
        raise HTTPException(400, "Stock must be greater than or equal to 0")

    if asset["status"] not in STATUS:
        raise HTTPException(400, "Invalid status")

    for a in assets:
        if a["id"] == asset_id:
            a.update(asset)
            return a

    raise HTTPException(404, "Asset not found")


@app.delete("/assets/{asset_id}")
def delete_asset(asset_id: int):

    for i, a in enumerate(assets):
        if a["id"] == asset_id:
            assets.pop(i)
            return {"message": "Asset deleted successfully"}

    raise HTTPException(404, "Asset not found")


# ====================== ALLOCATIONS ======================

@app.post("/allocations")
def create_allocation(allocation: dict):

    asset = None

    for a in assets:
        if a["id"] == allocation["asset_id"]:
            asset = a
            break

    if asset is None:
        raise HTTPException(404, "Asset not found")

    if asset["status"] != "READY":
        raise HTTPException(400, "Asset is not ready")

    if allocation["allocated_quantity"] <= 0:
        raise HTTPException(400, "Allocated quantity must be greater than 0")

    if allocation["allocated_quantity"] > asset["stock_available"]:
        raise HTTPException(400, "Not enough stock available")

    if not re.match(EMAIL_REGEX, allocation["employee_email"]):
        raise HTTPException(400, "Invalid email format")

    if allocation["duration_months"] < 1 or allocation["duration_months"] > 12:
        raise HTTPException(400, "Duration must be between 1 and 12 months")

    new_allocation = allocation.copy()
    new_allocation["id"] = len(allocations) + 1

    allocations.append(new_allocation)

    asset["stock_available"] -= allocation["allocated_quantity"]

    if asset["stock_available"] == 0:
        asset["status"] = "ALLOCATED"

    return new_allocation


@app.get("/allocations")
def get_allocations():
    return allocations