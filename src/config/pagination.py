from collections import OrderedDict

from rest_framework.pagination import LimitOffsetPagination as DRFLimitOffsetPagination
from rest_framework.response import Response


class LimitOffsetPagination(DRFLimitOffsetPagination):
    """limit/offset pagination with a ``{limit, offset, total, data}`` envelope."""

    default_limit = 10
    max_limit = 100

    def get_paginated_response(self, data):
        return Response(
            OrderedDict(
                [
                    ("limit", self.limit),
                    ("offset", self.offset),
                    ("total", self.count),
                    ("data", data),
                ]
            )
        )

    def get_paginated_response_schema(self, schema):
        return {
            "type": "object",
            "required": ["limit", "offset", "total", "data"],
            "properties": {
                "limit": {"type": "integer", "example": 10},
                "offset": {"type": "integer", "example": 0},
                "total": {"type": "integer", "example": 123},
                "data": schema,
            },
        }
