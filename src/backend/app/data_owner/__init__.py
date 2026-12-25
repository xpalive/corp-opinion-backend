from typing import Annotated

from fastapi import Depends

from backend.app.data_owner.data_owner_service import DataOwnerService


def get_data_owner_serv() -> DataOwnerService:
    return DataOwnerService()


DependsDataOwnerService = Annotated[
    DataOwnerService, Depends(get_data_owner_serv)
]
