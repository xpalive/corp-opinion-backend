from sqlalchemy import inspect

from backend.common.pagination import PageData, PaginationParam


class OrmMapper:
    def to_dict[S](self, obj: S) -> dict[str, S]:
        if isinstance(obj, dict):
            return obj
        return {c.key: getattr(obj, c.key) for c in inspect(obj).mapper.column_attrs}

    def to_dto[S, T](self, obj: S, dto_cls: type[T]) -> T:
        return dto_cls.model_validate(self.to_dict(obj))

    def list_to_dto[S, T](self, objs: list[S], dto_cls: type[T]) -> list[T]:
        return [self.to_dto(o, dto_cls) for o in objs]


class PageMapper:
    def __init__(self, orm_mapper: OrmMapper):
        self.orm_mapper = orm_mapper

    def build_page_data[S, T](
        self,
        dto_cls: type[T],
        pagination_param: PaginationParam,
        objs: list[S] | None = None,
        total: int = 0,
    ) -> PageData[T]:
        objs = [] if objs is None else objs
        items: list[T] = self.orm_mapper.list_to_dto(objs=objs, dto_cls=dto_cls)
        size = pagination_param.size
        page = pagination_param.page
        total_pages: int = (total + size - 1) // size
        page_data: PageData[T] = PageData(
            items=items, total=total, page=page, size=size, total_pages=total_pages
        )
        return page_data


orm_mapper = OrmMapper()
page_mapper = PageMapper(orm_mapper=orm_mapper)
