---
url: https://raw.githubusercontent.com/modal-labs/modal-client/py/v1.7.1/py/modal/image.py
retrieved: 2026-12-29
command: http-keyless scrape https://raw.githubusercontent.com/modal-labs/modal-client/py/v1.7.1/py/modal/image.py
statusCode: 200
transport: http-keyless
completeness: full
---
# Copyright Modal Labs 2026
from ._image import _Image, _ImageManager
from ._utils.async_utils import synchronize_api

Image = synchronize_api(_Image, target_module=__name__)
ImageManager = synchronize_api(_ImageManager, target_module=__name__)

