from fastapi import FastAPI,Request
from database import Database
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from routers import auth,vehicles
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title = "Welcome to Vehicle_rental_Fastapi")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173"
    ],
    allow_methods=["GET","POST"],
    allow_headers=["Content-Type"],
    allow_credentials=True
)

app.include_router(auth.router)
app.include_router(vehicles.router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app,port=8002)

