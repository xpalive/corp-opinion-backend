from sqlalchemy import inspect


class OrmMapper:
    def to_dict[S](self, obj: S) -> dict[str, S]:
        return {c.key: getattr(obj, c.key) for c in inspect(obj).mapper.column_attrs}

    def to_dto[S, T](self, obj: S, dto_cls: type[T]) -> T:
        return dto_cls.model_validate(self.orm_to_dict(obj))

    def list_to_dto[S, T](self, objs: list[S], dto_cls: type[T]) -> list[T]:
        return [self.orm_to_dto(o, dto_cls) for o in objs]


orm_mapper = OrmMapper()
