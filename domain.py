"""Compare synthetic archived images of the same industrial asset."""
from evidence import verify
from engine import ValidationError
from fixtures import surface, difference, changed_pixels

TITLE = "SiteChange AI"


def archived_pair():
    return {"asset_before": "panel-07", "asset_after": "panel-07",
            "before_id": "IMG-OLD", "after_id": "IMG-NEW",
            "before": surface(), "after": surface(True)}


def collect(data, tools, scenario):
    pair = tools.call("get_archived_image_pair", archived_pair)
    if pair["asset_before"] != pair["asset_after"]:
        raise ValidationError("Image asset identifiers differ")
    data["asset"] = pair["asset_before"]
    data["before"], data["after"] = pair["before"], pair["after"]
    data["evidence"] = {pair["before_id"]: {"type": "baseline", "asset": data["asset"]},
                        pair["after_id"]: {"type": "current", "asset": data["asset"]}}
    if scenario == "missing":
        del data["evidence"][pair["before_id"]]


def compare(data, tools, scenario):
    delta = tools.call("compute_pixel_difference", difference, data.pop("before"), data.pop("after"))
    pixels = tools.call("count_changed_pixels", changed_pixels, delta)
    data["preview"] = delta
    data["change_fraction"] = len(pixels) / (len(delta) * len(delta[0]))
    data["changed_pixels"] = len(pixels)


def assess(data, tools, scenario):
    count = data["changed_pixels"]
    data["findings"] = ([{"description": "Possible surface change", "pixels": count,
                          "evidence_ids": ["IMG-OLD", "IMG-NEW"]}] if count else [])
    data["notes"] = tools.call("get_comparison_guidance", lambda: [
        "Pixel differences may reflect lighting or alignment. Request visual confirmation."])


STEPS = [("archive_agent", collect), ("comparison_agent", compare),
         ("uncertainty_agent", assess), ("report_verifier", verify)]

