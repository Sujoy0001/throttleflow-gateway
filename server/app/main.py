from fastapi import FastAPI

app = FastAPI(title="ThrottleFlow Gateway")


@app.get("/")
def root():
    return {"message" : "Server is working..."}


@app.get("/health")
async def health():
    return {"status": "ok"}