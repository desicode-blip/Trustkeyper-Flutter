"""Private agreement PDF processing with pypdf, Pillow and ReportLab."""

from io import BytesIO
from types import SimpleNamespace
from PIL import Image
from pypdf import PdfReader, PdfWriter
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas
from backend.shared.compat import Buffer, UNDEFINED


class Page:
    def __init__(self, size):
        self.width, self.height = size
        self.stream = BytesIO()
        self.canvas = Canvas(self.stream, pagesize=(self.width, self.height))

    def pushOperators(self, *operators):
        for operator in operators:
            if operator[0] == "save":
                self.canvas.saveState()
            elif operator[0] == "restore":
                self.canvas.restoreState()
            elif operator[0] == "matrix":
                self.canvas.transform(*operator[1:])

    def drawImage(self, image, options):
        self.canvas.drawImage(
            ImageReader(BytesIO(image.bytes)),
            options.get("x", 0),
            options.get("y", 0),
            width=options.get("width", image.width),
            height=options.get("height", image.height),
            mask="auto",
        )

    def page(self):
        self.canvas.showPage()
        self.canvas.save()
        return PdfReader(BytesIO(self.stream.getvalue())).pages[0]

    def getSize(self, *_):
        return {"width": self.width, "height": self.height}


class LoadedPage:
    def __init__(self, page):
        self.source = page

    def getSize(self, *_):
        return {
            "width": float(self.source.mediabox.width),
            "height": float(self.source.mediabox.height),
        }


class PDFDocument:
    def __init__(self):
        self.pages = []
        self.isEncrypted = False

    @staticmethod
    def create(*_):
        return PDFDocument()

    @staticmethod
    def load(value, *_):
        document = PDFDocument()
        document.reader = PdfReader(BytesIO(bytes(value)), strict=True)
        document.isEncrypted = document.reader.is_encrypted
        if document.isEncrypted:
            raise ValueError("Encrypted PDF")
        document.pages = [LoadedPage(page) for page in document.reader.pages]
        return document

    def getPageCount(self, *_):
        return len(self.pages)

    def getPages(self, *_):
        return self.pages

    def addPage(self, value=UNDEFINED, *_):
        page = (
            value
            if isinstance(value, (Page, LoadedPage))
            else Page([595.28, 841.89] if value is UNDEFINED else value)
        )
        self.pages.append(page)
        return page

    def copyPages(self, source, indices, *_):
        return [source.pages[index] for index in indices]

    def _image(self, value):
        image = Image.open(BytesIO(bytes(value)))
        image.load()
        return SimpleNamespace(
            bytes=bytes(value), width=image.width, height=image.height
        )

    embedPng = _image
    embedJpg = _image

    def save(self, *_):
        writer = PdfWriter()
        for page in self.pages:
            writer.add_page(
                page.source if isinstance(page, LoadedPage) else page.page()
            )
        output = BytesIO()
        writer.write(output)
        return Buffer(output.getvalue())


def pushGraphicsState(*_):
    return ("save",)


def popGraphicsState(*_):
    return ("restore",)


def concatTransformationMatrix(*values):
    return ("matrix", *values)
