from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel

from pdf_service import generate_pdf

app = FastAPI(title="MarkdownForge PDF Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
        "http://0.0.0.0:3000",
        "https://markdown-to-pdf-frontend.vercel.app",  # Vercel production
        "*",  # Allow all origins
    ],
    allow_methods=["*"],  # Allow all methods
    allow_headers=["*"],  # Allow all headers
    allow_credentials=False,  # Set to False when using "*"
)


class PdfRequest(BaseModel):
    html: str
    filename: str = "document"
    pageSize: str = "A4"
    orientation: str = "portrait"
    pdfMargin: str = "Normal"
    showPageNumbers: bool = True
    pageNumberFormat: str = "N / Total"
    pageNumberPosition: str = "Bottom Center"
    showAuthor: bool = False
    author: str = ""
    showGeneratedDate: bool = False
    includeToc: bool = False


@app.post("/api/pdf")
async def export_pdf(req: PdfRequest) -> Response:
    pdf_bytes = await generate_pdf(req)
    safe_filename = (req.filename or "document").rstrip(".pdf") + ".pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{safe_filename}"',
            "Content-Length": str(len(pdf_bytes)),
        },
    )
