"""drf-spectacular doesn't know about adrf z(#947). It decides list-vs-detail by
`view.action == 'list'`, but adrf binds the a-prefixed names (alist, aretrieve,
...). Mapping them back fixes list detection (array responses, pagination,
filter/ordering params) and the create 201."""

from drf_spectacular.openapi import AutoSchema

ASYNC_TO_SYNC_ACTION = {
    "alist": "list",
    "acreate": "create",
    "aretrieve": "retrieve",
    "aupdate": "update",
    "partial_aupdate": "partial_update",
    "adestroy": "destroy",
}


class AsyncAwareAutoSchema(AutoSchema):
    def _is_list_view(self, serializer=None) -> bool:
        normalized = ASYNC_TO_SYNC_ACTION.get(getattr(self.view, "action", None))
        if normalized is not None:
            return normalized == "list"
        return super()._is_list_view(serializer)

    def _is_create_operation(self) -> bool:
        if self.method == "POST" and getattr(self.view, "action", None) == "acreate":
            return True
        return super()._is_create_operation()
