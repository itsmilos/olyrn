from fastapi import APIRouter

router = APIRouter(
    prefix="/conversations",
    tags=["test"],
)

@router.get("/test")
def test_router():
    return {"message": "Conversations route works!"}


