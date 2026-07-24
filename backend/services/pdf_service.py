import os

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas


class PDFService:
    """Service for automated generation of PDF documents."""

    # Dynamically determine the path to the directory with saved contracts
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    STORAGE_PATH = os.path.join(BASE_DIR, "static", "uploads", "contracts")

    @classmethod
    def generate_contract(cls, order_id: int, client_name: str, car_name: str, total_price: float) -> str:
        """
        Generates a sales contract and returns the absolute path to the saved file.
        """
        # Ensure the directory exists
        os.makedirs(cls.STORAGE_PATH, exist_ok=True)

        filename = f"contract_order_{order_id}.pdf"
        filepath = os.path.join(cls.STORAGE_PATH, filename)

        # Initialize the A4 canvas
        c = canvas.Canvas(filepath, pagesize=A4)

        # --- Header ---
        c.setFont("Helvetica-Bold", 16)
        c.drawString(2 * cm, 27 * cm, "OFFICIAL VEHICLE SALES CONTRACT")

        # --- Main Information ---
        c.setFont("Helvetica", 12)
        c.drawString(2 * cm, 25 * cm, f"Order Reference: #{order_id}")
        c.drawString(2 * cm, 24 * cm, f"Client Name: {client_name}")
        c.drawString(2 * cm, 23 * cm, f"Vehicle Model: {car_name}")

        # Format price with commas for thousands
        c.drawString(2 * cm, 22 * cm, f"Total Approved Price: ${total_price:,.2f}")

        c.setFont("Helvetica-Oblique", 10)
        c.drawString(2 * cm, 20 * cm, "This document serves as proof of purchase and configuration for Vento Rosso.")

        # --- Signatures Block ---
        c.setFont("Helvetica", 11)
        c.drawString(2 * cm, 16 * cm, "_______________________")
        c.drawString(2 * cm, 15.5 * cm, "Authorized Dealership")

        c.drawString(12 * cm, 16 * cm, "_______________________")
        c.drawString(12 * cm, 15.5 * cm, "Client Signature")

        # Save the file to disk
        c.save()

        return filepath