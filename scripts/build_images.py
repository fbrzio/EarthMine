"""Image layers for model E: cut the two 40 m magnetic grids to the study box, then build the picture stacks.

Usage: build_images.py     (needs raw/mag_40m/rtp_40m.zip and rtp_1vd_40m.zip)
"""
import json

from build_mag40_features import crop

from earthmine.features import images

if __name__ == "__main__":
    for name in ("rtp_40m", "rtp_1vd_40m"):
        print("crop ready:", crop(name), flush=True)
    print(json.dumps(images.build(), indent=1))
